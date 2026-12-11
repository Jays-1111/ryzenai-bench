# Copyright (C) 2024 - 2026 Advanced Micro Devices, Inc. All rights reserved.

import json
import os
from abc import ABC, abstractmethod

import numpy as np
import onnxruntime_genai as og
from transformers import AutoTokenizer


class BaseTokenizer(ABC):
    """Abstract base class for tokenizers."""

    @abstractmethod
    def encode(self, text):
        pass

    @abstractmethod
    def decode(self, tokens):
        pass

    @abstractmethod
    def get_prompt_length(self, tokens):
        pass

    @abstractmethod
    def set_params(self, prompt_length, tokens):
        pass


class ChatGLMTokenizer(BaseTokenizer):
    """Tokenizer for ChatGLM model."""

    def __init__(self, model_path):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)

    def encode(self, text):
        return self.tokenizer.build_chat_input(text)["input_ids"].cpu().numpy()

    def decode(self, tokens):
        return self.tokenizer.decode(tokens)

    def get_prompt_length(self, tokens):
        return tokens.shape[1]

    def set_params(self, prompt_length, tokens):
        input_ids = tokens[:, : prompt_length - 1]
        end_special_token = tokens[-1][-1]
        input_ids = np.concatenate([input_ids, np.array([[end_special_token]])], axis=1)
        return input_ids


class ONNXTokenizerWrapper(BaseTokenizer):
    """Tokenizer wrapper for ONNX-based models (LLaMA, Phi, Mistral, Qwen)."""

    def __init__(self, model):
        self.tokenizer = og.Tokenizer(model)

    def encode(self, text):
        return self.tokenizer.encode(text)

    def decode(self, tokens):
        return self.tokenizer.decode(tokens)

    def get_prompt_length(self, tokens):
        return len(tokens)

    def set_params(self, prompt_length, tokens):
        input_ids = tokens[: prompt_length - 1]  # Truncate to the required length
        end_special_token = tokens[-1]  # Get the last token
        if isinstance(input_ids, np.ndarray):
            input_ids = np.append(input_ids, end_special_token)
        else:
            input_ids.append(end_special_token)
        return input_ids


class Qwen2Tokenizer(ONNXTokenizerWrapper):
    """Tokenizer for Qwen2/Qwen2.5-Instruct models.

    Wraps each user turn in <|im_start|>/<|im_end|> with no system turn. We do
    NOT route Qwen2.5 through ChatTemplateTokenizer: its chat_template.jinja
    injects Qwen's default system prompt, and under the accuracy harness's greedy
    decoding that longer context makes 1.5B degenerate into a repetition loop that
    never emits <|im_end|> (it's clean under sampling / model_chat.py). This
    no-system wrapper keeps greedy output deterministic and matches the pinned
    qwen25 golden.
    """

    def encode(self, text):
        formatted = f"<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n"
        return super().encode(formatted)


class ChatTemplateTokenizer(ONNXTokenizerWrapper):
    """Instruct-model tokenizer that applies the model's own chat template.

    Instruct models degenerate (repeat, emit an immediate EOS, or echo the
    prompt) unless each user turn is wrapped in the model's control tokens.
    Instead of hardcoding those tokens per model, render the shipped
    ``chat_template.jinja`` through the OGA tokenizer (the same path as
    ``model_chat.py``), so the turn boundaries match training exactly. A model
    that ships no template falls back to plain completion encoding.
    """

    def __init__(self, model, model_path):
        super().__init__(model)
        self.template_str = None
        jinja_path = os.path.join(model_path, "chat_template.jinja")
        if os.path.exists(jinja_path):
            with open(jinja_path, encoding="utf-8") as f:
                self.template_str = f.read()

    def encode(self, text):
        if not self.template_str:
            return super().encode(text)
        messages = f'[{{"role": "user", "content": {json.dumps(text)}}}]'
        templated = self.tokenizer.apply_chat_template(
            messages=messages, add_generation_prompt=True, template_str=self.template_str
        )
        return super().encode(templated)


def get_tokenizer(model_path, model_type, model):
    """Returns the appropriate tokenizer instance based on model type."""
    tokenizer_classes = {
        "chatglm": ChatGLMTokenizer,
        "llama": ONNXTokenizerWrapper,
        "phi": ONNXTokenizerWrapper,
        "mistral": ONNXTokenizerWrapper,
        "qwen": ONNXTokenizerWrapper,
        "qwen2": Qwen2Tokenizer,
        "hunyuandensev1": ChatTemplateTokenizer,
        "gemma4": ChatTemplateTokenizer,
        "lfm2": ChatTemplateTokenizer,
    }

    cls = tokenizer_classes.get(model_type)
    if cls is None:
        print(f"Warning: Unsupported model type '{model_type}'. Defaulting to ONNXTokenizerWrapper.")
        return ONNXTokenizerWrapper(model)

    # ChatGLM needs the on-disk HF assets (model_path); the chat-template class
    # needs both the og.Model (tokenizer) and model_path (to read
    # chat_template.jinja); the ONNX-wrapper family takes just the og.Model.
    if cls is ChatGLMTokenizer:
        return cls(model_path)
    if cls is ChatTemplateTokenizer:
        tok = cls(model, model_path)
        if tok.template_str:
            print(f"Model type '{model_type}': applying chat template.")
        else:
            print(f"Model type '{model_type}': no chat_template.jinja found; using plain encoding.")
        return tok
    return cls(model)
