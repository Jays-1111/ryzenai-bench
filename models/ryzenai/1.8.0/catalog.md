# RyzenAI 1.8.0 Supported Model Catalog

模型会下载到 `models/ryzenai/1.8.0/<repo-id>`，其中 `/` 会替换为 `__`。

选择模型后可运行：

```powershell
python -m rai_bench.model_catalog download <repo_id> --project-root . --version 1.8.0
```

## hybrid

| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |
| ---: | --- | --- | --- | --- | --- | ---: | --- |
| 1 | `amd/Llama-3.1-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.1-8B_rai_1.8.0_hybrid` |
| 2 | `amd/Llama-3.2-1B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B-Instruct_rai_1.8.0_hybrid` |
| 3 | `amd/Llama-3.2-1B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B_rai_1.8.0_hybrid` |
| 4 | `amd/Llama-3.2-3B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B-Instruct_rai_1.8.0_hybrid` |
| 5 | `amd/Llama-3.2-3B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B_rai_1.8.0_hybrid` |
| 6 | `amd/Meta-Llama-3-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Meta-Llama-3-8B_rai_1.8.0_hybrid` |
| 7 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Meta-Llama-3.1-8B-Instruct_rai_1.8.0_hybrid` |
| 8 | `amd/Mistral-7B-Instruct-v0.2_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.2_rai_1.8.0_hybrid` |
| 9 | `amd/Mistral-7B-Instruct-v0.3_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.3_rai_1.8.0_hybrid` |
| 10 | `amd/Phi-3.5-mini-instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Phi-3.5-mini-instruct_rai_1.8.0_hybrid` |
| 11 | `amd/Phi-4-mini-instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Phi-4-mini-instruct_rai_1.8.0_hybrid` |
| 12 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen-2.5_1.5B_Instruct_rai_1.8.0_hybrid` |
| 13 | `amd/Qwen2.5-0.5B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-0.5B-Instruct_rai_1.8.0_hybrid` |
| 14 | `amd/Qwen2.5-7B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-7B-Instruct_rai_1.8.0_hybrid` |
| 15 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_hybrid` |
| 16 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-7B-Instruct_rai_1.8.0_hybrid` |
| 17 | `amd/Qwen2.5_3B_Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5_3B_Instruct_rai_1.8.0_hybrid` |
| 18 | `amd/Qwen3-1.7B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-1.7B_rai_1.8.0_hybrid` |
| 19 | `amd/Qwen3-4B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-4B_rai_1.8.0_hybrid` |
| 20 | `amd/Qwen3-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-8B_rai_1.8.0_hybrid` |
| 21 | `amd/SmolLM2-135M-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.8.0\amd__SmolLM2-135M-Instruct_rai_1.8.0_hybrid` |

## npu_16k

| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |
| ---: | --- | --- | --- | --- | --- | ---: | --- |
| 1 | `amd/Gemma-3-4b_rai_1.8.0_npu_16K` | `vlm` | `text,image` | `vlm_run,vlm_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Gemma-3-4b_rai_1.8.0_npu_16K` |
| 2 | `amd/gpt-oss-20B_eager_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__gpt-oss-20B_eager_rai_1.8.0_npu_16K` |
| 3 | `amd/Llama-3.1-8B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.1-8B_rai_1.8.0_npu_16K` |
| 4 | `amd/Llama-3.2-1B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B-Instruct_rai_1.8.0_npu_16K` |
| 5 | `amd/Llama-3.2-1B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B_rai_1.8.0_npu_16K` |
| 6 | `amd/Llama-3.2-3B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B-Instruct_rai_1.8.0_npu_16K` |
| 7 | `amd/Llama-3.2-3B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B_rai_1.8.0_npu_16K` |
| 8 | `amd/Meta-Llama-3-8B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Meta-Llama-3-8B_rai_1.8.0_npu_16K` |
| 9 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Meta-Llama-3.1-8B-Instruct_rai_1.8.0_npu_16K` |
| 10 | `amd/Mistral-7B-Instruct-v0.2_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.2_rai_1.8.0_npu_16K` |
| 11 | `amd/Mistral-7B-Instruct-v0.3_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.3_rai_1.8.0_npu_16K` |
| 12 | `amd/Phi-3.5-mini-instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Phi-3.5-mini-instruct_rai_1.8.0_npu_16K` |
| 13 | `amd/Phi-4-mini-instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Phi-4-mini-instruct_rai_1.8.0_npu_16K` |
| 14 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen-2.5_1.5B_Instruct_rai_1.8.0_npu_16K` |
| 15 | `amd/Qwen2.5-0.5B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-0.5B-Instruct_rai_1.8.0_npu_16K` |
| 16 | `amd/Qwen2.5-7B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-7B-Instruct_rai_1.8.0_npu_16K` |
| 17 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_npu_16K` |
| 18 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-7B-Instruct_rai_1.8.0_npu_16K` |
| 19 | `amd/Qwen2.5_3B_Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen2.5_3B_Instruct_rai_1.8.0_npu_16K` |
| 20 | `amd/Qwen3-1.7B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-1.7B_rai_1.8.0_npu_16K` |
| 21 | `amd/Qwen3-4B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-4B_rai_1.8.0_npu_16K` |
| 22 | `amd/Qwen3-8B_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-8B_rai_1.8.0_npu_16K` |
| 23 | `amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K` | `vlm` | `text,image` | `vlm_run,vlm_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K` |
| 24 | `amd/SmolLM2-135M-Instruct_rai_1.8.0_npu_16K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__SmolLM2-135M-Instruct_rai_1.8.0_npu_16K` |
| 25 | `amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K` | `vlm` | `text,image` | `vlm_run,vlm_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.8.0\amd__VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K` |

## npu_4k

| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |
| ---: | --- | --- | --- | --- | --- | ---: | --- |
| 1 | `amd/embeddinggemma-300m_npu_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__embeddinggemma-300m_npu_rai_1.8.0_npu_4K` |
| 2 | `amd/Llama-3.1-8B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Llama-3.1-8B_rai_1.8.0_npu_4K` |
| 3 | `amd/Llama-3.2-1B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B-Instruct_rai_1.8.0_npu_4K` |
| 4 | `amd/Llama-3.2-1B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Llama-3.2-1B_rai_1.8.0_npu_4K` |
| 5 | `amd/Llama-3.2-3B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B-Instruct_rai_1.8.0_npu_4K` |
| 6 | `amd/Llama-3.2-3B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Llama-3.2-3B_rai_1.8.0_npu_4K` |
| 7 | `amd/Meta-Llama-3-8B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Meta-Llama-3-8B_rai_1.8.0_npu_4K` |
| 8 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Meta-Llama-3.1-8B-Instruct_rai_1.8.0_npu_4K` |
| 9 | `amd/Mistral-7B-Instruct-v0.2_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.2_rai_1.8.0_npu_4K` |
| 10 | `amd/Mistral-7B-Instruct-v0.3_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Mistral-7B-Instruct-v0.3_rai_1.8.0_npu_4K` |
| 11 | `amd/neutts-air_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__neutts-air_rai_1.8.0_npu_4K` |
| 12 | `amd/neutts-nano_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__neutts-nano_rai_1.8.0_npu_4K` |
| 13 | `amd/Phi-3.5-mini-instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Phi-3.5-mini-instruct_rai_1.8.0_npu_4K` |
| 14 | `amd/Phi-4-mini-instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Phi-4-mini-instruct_rai_1.8.0_npu_4K` |
| 15 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen-2.5_1.5B_Instruct_rai_1.8.0_npu_4K` |
| 16 | `amd/Qwen2.5-0.5B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen2.5-0.5B-Instruct_rai_1.8.0_npu_4K` |
| 17 | `amd/Qwen2.5-7B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen2.5-7B-Instruct_rai_1.8.0_npu_4K` |
| 18 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_npu_4K` |
| 19 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen2.5-Coder-7B-Instruct_rai_1.8.0_npu_4K` |
| 20 | `amd/Qwen2.5_3B_Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen2.5_3B_Instruct_rai_1.8.0_npu_4K` |
| 21 | `amd/Qwen3-1.7B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen3-1.7B_rai_1.8.0_npu_4K` |
| 22 | `amd/Qwen3-4B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen3-4B_rai_1.8.0_npu_4K` |
| 23 | `amd/Qwen3-8B_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__Qwen3-8B_rai_1.8.0_npu_4K` |
| 24 | `amd/SmolLM2-135M-Instruct_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__SmolLM2-135M-Instruct_rai_1.8.0_npu_4K` |
| 25 | `amd/translategemma-4b-it_rai_1.8.0_npu_4K` | `llm` | `text` | `model_chat,model_benchmark` | `npu_full_fusion` | 4096 | `models\ryzenai\1.8.0\amd__translategemma-4b-it_rai_1.8.0_npu_4K` |
