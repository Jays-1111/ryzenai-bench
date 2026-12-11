# RyzenAI 1.9.0 Supported Model Catalog

模型会下载到 `models/ryzenai/1.9.0/<repo-id>`，其中 `/` 会替换为 `__`。

选择模型后可运行：

```powershell
python -m rai_bench.model_catalog download <repo_id> --project-root . --version 1.9.0
```

## hybrid

| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |
| ---: | --- | --- | --- | --- | --- | ---: | --- |
| 1 | `amd/Llama-3.1-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.1-8B_rai_1.8.0_hybrid` |
| 2 | `amd/Llama-3.2-1B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-1B-Instruct_rai_1.8.0_hybrid` |
| 3 | `amd/Llama-3.2-1B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-1B_rai_1.8.0_hybrid` |
| 4 | `amd/Llama-3.2-3B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-3B-Instruct_rai_1.8.0_hybrid` |
| 5 | `amd/Llama-3.2-3B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-3B_rai_1.8.0_hybrid` |
| 6 | `amd/Meta-Llama-3-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Meta-Llama-3-8B_rai_1.8.0_hybrid` |
| 7 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Meta-Llama-3.1-8B-Instruct_rai_1.8.0_hybrid` |
| 8 | `amd/Mistral-7B-Instruct-v0.2_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Mistral-7B-Instruct-v0.2_rai_1.8.0_hybrid` |
| 9 | `amd/Mistral-7B-Instruct-v0.3_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Mistral-7B-Instruct-v0.3_rai_1.8.0_hybrid` |
| 10 | `amd/Phi-3.5-mini-instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Phi-3.5-mini-instruct_rai_1.8.0_hybrid` |
| 11 | `amd/Phi-4-mini-instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Phi-4-mini-instruct_rai_1.8.0_hybrid` |
| 12 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen-2.5_1.5B_Instruct_rai_1.8.0_hybrid` |
| 13 | `amd/Qwen2.5-0.5B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-0.5B-Instruct_rai_1.8.0_hybrid` |
| 14 | `amd/Qwen2.5-7B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-7B-Instruct_rai_1.8.0_hybrid` |
| 15 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.8.0_hybrid` |
| 16 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-Coder-7B-Instruct_rai_1.8.0_hybrid` |
| 17 | `amd/Qwen2.5_3B_Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5_3B_Instruct_rai_1.8.0_hybrid` |
| 18 | `amd/Qwen3-1.7B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-1.7B_rai_1.8.0_hybrid` |
| 19 | `amd/Qwen3-4B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-4B_rai_1.8.0_hybrid` |
| 20 | `amd/Qwen3-8B_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-8B_rai_1.8.0_hybrid` |
| 21 | `amd/SmolLM2-135M-Instruct_rai_1.8.0_hybrid` | `llm` | `text` | `model_chat,model_benchmark` | `hybrid` | 16000 | `models\ryzenai\1.9.0\amd__SmolLM2-135M-Instruct_rai_1.8.0_hybrid` |

## npu

| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |
| ---: | --- | --- | --- | --- | --- | ---: | --- |
| 1 | `amd/gemma-4-12B-it_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__gemma-4-12B-it_rai_1.9.0_npu` |
| 2 | `amd/gemma-4-e2b-it-mobius-int4_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__gemma-4-e2b-it-mobius-int4_rai_1.9.0_npu` |
| 3 | `amd/gemma-4-e4b-it-mobius-int4_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__gemma-4-e4b-it-mobius-int4_rai_1.9.0_npu` |
| 4 | `amd/gpt-oss-20b_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__gpt-oss-20b_rai_1.9.0_npu` |
| 5 | `amd/granite-4.1-8b_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__granite-4.1-8b_rai_1.9.0_npu` |
| 6 | `amd/Hunyuan-0.5B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Hunyuan-0.5B-Instruct_rai_1.9.0_npu` |
| 7 | `amd/Hunyuan-1.8B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Hunyuan-1.8B-Instruct_rai_1.9.0_npu` |
| 8 | `amd/Hunyuan-4B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Hunyuan-4B-Instruct_rai_1.9.0_npu` |
| 9 | `amd/Hunyuan-7B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Hunyuan-7B-Instruct_rai_1.9.0_npu` |
| 10 | `amd/HY-MT1.5-1.8B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__HY-MT1.5-1.8B_rai_1.9.0_npu` |
| 11 | `amd/HY-MT1.5-7B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__HY-MT1.5-7B_rai_1.9.0_npu` |
| 12 | `amd/Hy-MT2-1.8B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Hy-MT2-1.8B_rai_1.9.0_npu` |
| 13 | `amd/Llama-3.1-8B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.1-8B_rai_1.9.0_npu` |
| 14 | `amd/Llama-3.2-1B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-1B-Instruct_rai_1.9.0_npu` |
| 15 | `amd/Llama-3.2-1B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-1B_rai_1.9.0_npu` |
| 16 | `amd/Llama-3.2-3B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-3B-Instruct_rai_1.9.0_npu` |
| 17 | `amd/Llama-3.2-3B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Llama-3.2-3B_rai_1.9.0_npu` |
| 18 | `amd/Meta-Llama-3-8B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Meta-Llama-3-8B_rai_1.9.0_npu` |
| 19 | `amd/Meta-Llama-3.1-8B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Meta-Llama-3.1-8B-Instruct_rai_1.9.0_npu` |
| 20 | `amd/Mistral-7B-Instruct-v0.2_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Mistral-7B-Instruct-v0.2_rai_1.9.0_npu` |
| 21 | `amd/Mistral-7B-Instruct-v0.3_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Mistral-7B-Instruct-v0.3_rai_1.9.0_npu` |
| 22 | `amd/Phi-3-mini-128k-instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Phi-3-mini-128k-instruct_rai_1.9.0_npu` |
| 23 | `amd/Phi-3.5-mini-instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Phi-3.5-mini-instruct_rai_1.9.0_npu` |
| 24 | `amd/Phi-4-mini-instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Phi-4-mini-instruct_rai_1.9.0_npu` |
| 25 | `amd/phi-4_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__phi-4_rai_1.9.0_npu` |
| 26 | `amd/Qwen-2.5_1.5B_Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen-2.5_1.5B_Instruct_rai_1.9.0_npu` |
| 27 | `amd/Qwen2-1.5B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2-1.5B_rai_1.9.0_npu` |
| 28 | `amd/Qwen2-7B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2-7B_rai_1.9.0_npu` |
| 29 | `amd/Qwen2.5-0.5B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-0.5B-Instruct_rai_1.9.0_npu` |
| 30 | `amd/Qwen2.5-7B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-7B-Instruct_rai_1.9.0_npu` |
| 31 | `amd/Qwen2.5-Coder-1.5B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-Coder-1.5B-Instruct_rai_1.9.0_npu` |
| 32 | `amd/Qwen2.5-Coder-7B-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5-Coder-7B-Instruct_rai_1.9.0_npu` |
| 33 | `amd/Qwen2.5_3B_Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen2.5_3B_Instruct_rai_1.9.0_npu` |
| 34 | `amd/Qwen3-1.7B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-1.7B_rai_1.9.0_npu` |
| 35 | `amd/Qwen3-4B-Instruct-2507_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-4B-Instruct-2507_rai_1.9.0_npu` |
| 36 | `amd/Qwen3-4B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-4B_rai_1.9.0_npu` |
| 37 | `amd/Qwen3-8B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-8B_rai_1.9.0_npu` |
| 38 | `amd/Qwen3-VL-4B-Instruct_rai_1.9.0_npu` | `vlm` | `text,image` | `vlm_run,vlm_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3-VL-4B-Instruct_rai_1.9.0_npu` |
| 39 | `amd/Qwen3.5_4B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3.5_4B_rai_1.9.0_npu` |
| 40 | `amd/Qwen3.5_9B_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__Qwen3.5_9B_rai_1.9.0_npu` |
| 41 | `amd/SmolLM2-135M-Instruct_rai_1.9.0_npu` | `llm` | `text` | `model_chat,model_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__SmolLM2-135M-Instruct_rai_1.9.0_npu` |
| 42 | `amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.9.0_npu` | `vlm` | `text,image` | `vlm_run,vlm_benchmark` | `npu_token_fusion` | 16000 | `models\ryzenai\1.9.0\amd__VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.9.0_npu` |
