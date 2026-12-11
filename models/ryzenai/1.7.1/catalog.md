# RyzenAI 1.7.1 Supported Model Catalog

模型会下载到 `models/ryzenai/1.7.1/<repo-id>`，其中 `/` 会替换为 `__`。

`qwen3_legacy_1.7_hybrid` 不是 1.7.1 collection 成员，而是 AMD 官方 RyzenAI 1.7 hybrid Qwen3 仓库，作为兼容扩展列出。

选择模型后可运行：

```powershell
python -m rai_bench.model_catalog download <repo_id> --project-root . --version 1.7.1
```

## hybrid

| # | Repo ID | Mode | Context | Local Dir |
| ---: | --- | --- | ---: | --- |
| 1 | `amd/CodeLlama-7b-Instruct-hf_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__CodeLlama-7b-Instruct-hf_rai_1.7.1_hybrid` |
| 2 | `amd/DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_hybrid` |
| 3 | `amd/DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_hybrid` |
| 4 | `amd/DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_hybrid` |
| 5 | `amd/Llama-2-7b-chat-hf_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-2-7b-chat-hf_rai_1.7.1_hybrid` |
| 6 | `amd/Llama-2-7b-hf_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-2-7b-hf_rai_1.7.1_hybrid` |
| 7 | `amd/Llama-3.1-8B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.1-8B_rai_1.7.1_hybrid` |
| 8 | `amd/Llama-3.2-1B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B-Instruct_rai_1.7.1_hybrid` |
| 9 | `amd/Llama-3.2-1B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B_rai_1.7.1_hybrid` |
| 10 | `amd/Llama-3.2-3B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B-Instruct_rai_1.7.1_hybrid` |
| 11 | `amd/Llama-3.2-3B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B_rai_1.7.1_hybrid` |
| 12 | `amd/Meta-Llama-3-8B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Meta-Llama-3-8B_rai_1.7.1_hybrid` |
| 13 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Meta-Llama-3.1-8B-Instruct_rai_1.7.1_hybrid` |
| 14 | `amd/Mistral-7B-Instruct-v0.1_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.1_rai_1.7.1_hybrid` |
| 15 | `amd/Mistral-7B-Instruct-v0.2_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.2_rai_1.7.1_hybrid` |
| 16 | `amd/Mistral-7B-Instruct-v0.3_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.3_rai_1.7.1_hybrid` |
| 17 | `amd/Mistral-7B-v0.3_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-v0.3_rai_1.7.1_hybrid` |
| 18 | `amd/Phi-3-mini-128k-instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Phi-3-mini-128k-instruct_rai_1.7.1_hybrid` |
| 19 | `amd/Phi-3-mini-4k-instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Phi-3-mini-4k-instruct_rai_1.7.1_hybrid` |
| 20 | `amd/Phi-3.5-mini-instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Phi-3.5-mini-instruct_rai_1.7.1_hybrid` |
| 21 | `amd/Phi-4-mini-instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Phi-4-mini-instruct_rai_1.7.1_hybrid` |
| 22 | `amd/Phi-4-mini-reasoning_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Phi-4-mini-reasoning_rai_1.7.1_hybrid` |
| 23 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen-2.5_1.5B_Instruct_rai_1.7.1_hybrid` |
| 24 | `amd/Qwen2-1.5B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2-1.5B_rai_1.7.1_hybrid` |
| 25 | `amd/Qwen2-7B_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2-7B_rai_1.7.1_hybrid` |
| 26 | `amd/Qwen2.5-0.5B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-0.5B-Instruct_rai_1.7.1_hybrid` |
| 27 | `amd/Qwen2.5-7B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-7B-Instruct_rai_1.7.1_hybrid` |
| 28 | `amd/Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_hybrid` |
| 29 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_hybrid` |
| 30 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-7B-Instruct_rai_1.7.1_hybrid` |
| 31 | `amd/Qwen2.5_3B_Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5_3B_Instruct_rai_1.7.1_hybrid` |
| 32 | `amd/SmolLM-135M-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__SmolLM-135M-Instruct_rai_1.7.1_hybrid` |
| 33 | `amd/SmolLM2-135M-Instruct_rai_1.7.1_hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__SmolLM2-135M-Instruct_rai_1.7.1_hybrid` |

## npu_16k

| # | Repo ID | Mode | Context | Local Dir |
| ---: | --- | --- | ---: | --- |
| 1 | `amd/CodeLlama-7b-Instruct-hf_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__CodeLlama-7b-Instruct-hf_rai_1.7.1_npu_16K` |
| 2 | `amd/DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_npu_16K` |
| 3 | `amd/DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_npu_16K` |
| 4 | `amd/DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_npu_16K` |
| 5 | `amd/Llama-3.1-8B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.1-8B_rai_1.7.1_npu_16K` |
| 6 | `amd/Llama-3.2-1B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B-Instruct_rai_1.7.1_npu_16K` |
| 7 | `amd/Llama-3.2-1B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B_rai_1.7.1_npu_16K` |
| 8 | `amd/Llama-3.2-3B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B-Instruct_rai_1.7.1_npu_16K` |
| 9 | `amd/Llama-3.2-3B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B_rai_1.7.1_npu_16K` |
| 10 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Meta-Llama-3.1-8B-Instruct_rai_1.7.1_npu_16K` |
| 11 | `amd/Mistral-7B-Instruct-v0.1_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.1_rai_1.7.1_npu_16K` |
| 12 | `amd/Mistral-7B-Instruct-v0.2_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.2_rai_1.7.1_npu_16K` |
| 13 | `amd/Mistral-7B-Instruct-v0.3_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.3_rai_1.7.1_npu_16K` |
| 14 | `amd/Mistral-7B-v0.3_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Mistral-7B-v0.3_rai_1.7.1_npu_16K` |
| 15 | `amd/Phi-3-mini-128k-instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Phi-3-mini-128k-instruct_rai_1.7.1_npu_16K` |
| 16 | `amd/Phi-3.5-mini-instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Phi-3.5-mini-instruct_rai_1.7.1_npu_16K` |
| 17 | `amd/Phi-4-mini-instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Phi-4-mini-instruct_rai_1.7.1_npu_16K` |
| 18 | `amd/Phi-4-mini-reasoning_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Phi-4-mini-reasoning_rai_1.7.1_npu_16K` |
| 19 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen-2.5_1.5B_Instruct_rai_1.7.1_npu_16K` |
| 20 | `amd/Qwen2-1.5B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2-1.5B_rai_1.7.1_npu_16K` |
| 21 | `amd/Qwen2-7B_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2-7B_rai_1.7.1_npu_16K` |
| 22 | `amd/Qwen2.5-0.5B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-0.5B-Instruct_rai_1.7.1_npu_16K` |
| 23 | `amd/Qwen2.5-7B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-7B-Instruct_rai_1.7.1_npu_16K` |
| 24 | `amd/Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_npu_16K` |
| 25 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_npu_16K` |
| 26 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-7B-Instruct_rai_1.7.1_npu_16K` |
| 27 | `amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_16K` | `npu_token_fusion` | 16000 | `models\ryzenai\1.7.1\amd__Qwen2.5_3B_Instruct_rai_1.7.1_npu_16K` |

## npu_4k

| # | Repo ID | Mode | Context | Local Dir |
| ---: | --- | --- | ---: | --- |
| 1 | `amd/CodeLlama-7b-Instruct-hf_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__CodeLlama-7b-Instruct-hf_rai_1.7.1_npu_4K` |
| 2 | `amd/DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Llama-8B_rai_1.7.1_npu_4K` |
| 3 | `amd/DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-1.5B_rai_1.7.1_npu_4K` |
| 4 | `amd/DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__DeepSeek-R1-Distill-Qwen-7B_rai_1.7.1_npu_4K` |
| 5 | `amd/gemma-3-4b-it_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__gemma-3-4b-it_rai_1.7.1_npu_4K` |
| 6 | `amd/gpt-oss-20b_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__gpt-oss-20b_rai_1.7.1_npu_4K` |
| 7 | `amd/Llama-2-7b-chat-hf_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-2-7b-chat-hf_rai_1.7.1_npu_4K` |
| 8 | `amd/Llama-2-7b-hf_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-2-7b-hf_rai_1.7.1_npu_4K` |
| 9 | `amd/Llama-3.1-8B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-3.1-8B_rai_1.7.1_npu_4K` |
| 10 | `amd/Llama-3.2-1B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B-Instruct_rai_1.7.1_npu_4K` |
| 11 | `amd/Llama-3.2-1B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-3.2-1B_rai_1.7.1_npu_4K` |
| 12 | `amd/Llama-3.2-3B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B-Instruct_rai_1.7.1_npu_4K` |
| 13 | `amd/Llama-3.2-3B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Llama-3.2-3B_rai_1.7.1_npu_4K` |
| 14 | `amd/Meta-Llama-3-8B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Meta-Llama-3-8B_rai_1.7.1_npu_4K` |
| 15 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Meta-Llama-3.1-8B-Instruct_rai_1.7.1_npu_4K` |
| 16 | `amd/Mistral-7B-Instruct-v0.1_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.1_rai_1.7.1_npu_4K` |
| 17 | `amd/Mistral-7B-Instruct-v0.2_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.2_rai_1.7.1_npu_4K` |
| 18 | `amd/Mistral-7B-Instruct-v0.3_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Mistral-7B-Instruct-v0.3_rai_1.7.1_npu_4K` |
| 19 | `amd/Mistral-7B-v0.3_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Mistral-7B-v0.3_rai_1.7.1_npu_4K` |
| 20 | `amd/Phi-3-mini-128k-instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Phi-3-mini-128k-instruct_rai_1.7.1_npu_4K` |
| 21 | `amd/Phi-3-mini-4k-instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Phi-3-mini-4k-instruct_rai_1.7.1_npu_4K` |
| 22 | `amd/Phi-3.5-mini-instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Phi-3.5-mini-instruct_rai_1.7.1_npu_4K` |
| 23 | `amd/Phi-4-mini-instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Phi-4-mini-instruct_rai_1.7.1_npu_4K` |
| 24 | `amd/Phi-4-mini-reasoning_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Phi-4-mini-reasoning_rai_1.7.1_npu_4K` |
| 25 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen-2.5_1.5B_Instruct_rai_1.7.1_npu_4K` |
| 26 | `amd/Qwen2-1.5B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2-1.5B_rai_1.7.1_npu_4K` |
| 27 | `amd/Qwen2-7B_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2-7B_rai_1.7.1_npu_4K` |
| 28 | `amd/Qwen2.5-0.5B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5-0.5B-Instruct_rai_1.7.1_npu_4K` |
| 29 | `amd/Qwen2.5-7B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5-7B-Instruct_rai_1.7.1_npu_4K` |
| 30 | `amd/Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-0.5B-Instruct_rai_1.7.1_npu_4K` |
| 31 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.7.1_npu_4K` |
| 32 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5-Coder-7B-Instruct_rai_1.7.1_npu_4K` |
| 33 | `amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K` |
| 34 | `amd/SmolLM-135M-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__SmolLM-135M-Instruct_rai_1.7.1_npu_4K` |
| 35 | `amd/SmolLM2-135M-Instruct_rai_1.7.1_npu_4K` | `npu_full_fusion` | 4096 | `models\ryzenai\1.7.1\amd__SmolLM2-135M-Instruct_rai_1.7.1_npu_4K` |

## npu_lfm2

| # | Repo ID | Mode | Context | Local Dir |
| ---: | --- | --- | ---: | --- |
| 1 | `amd/LFM2-1.2B-ONNX_rai_1.7.1` | `npu_lfm2` |  | `models\ryzenai\1.7.1\amd__LFM2-1.2B-ONNX_rai_1.7.1` |
| 2 | `amd/LFM2-2.6B-ONNX_rai_1.7.1` | `npu_lfm2` |  | `models\ryzenai\1.7.1\amd__LFM2-2.6B-ONNX_rai_1.7.1` |
| 3 | `amd/LFM2.5-1.2B-Thinking-ONNX_rai_1.7.1` | `npu_lfm2` |  | `models\ryzenai\1.7.1\amd__LFM2.5-1.2B-Thinking-ONNX_rai_1.7.1` |

## qwen3_legacy_1.7_hybrid

| # | Repo ID | Mode | Context | Local Dir |
| ---: | --- | --- | ---: | --- |
| 1 | `amd/Qwen3-1.7B-awq-quant-onnx-hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen3-1.7B-awq-quant-onnx-hybrid` |
| 2 | `amd/Qwen3-14B-onnx-ryzenai-1.7-hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen3-14B-onnx-ryzenai-1.7-hybrid` |
| 3 | `amd/Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid` |
| 4 | `amd/Qwen3-8B-awq-quant-onnx-ryzenai-1.7-hybrid` | `hybrid` | 16000 | `models\ryzenai\1.7.1\amd__Qwen3-8B-awq-quant-onnx-ryzenai-1.7-hybrid` |
