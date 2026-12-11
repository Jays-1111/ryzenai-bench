# 模型 Catalog 指南

模型 catalog 按 SDK 版本隔离：

```text
models/ryzenai/1.7.1/catalog.json
models/ryzenai/1.8.0/catalog.json
```

## 1.7.1

当前 `models/ryzenai/1.7.1/catalog.json` 覆盖 OGA 文本 LLM，共 102 个模型：

- `hybrid`：33 个
- `npu_16k`：27 个
- `npu_4k`：35 个
- `npu_lfm2`：3 个
- `qwen3_legacy_1.7_hybrid`：4 个

这些 1.7.1 条目是文本模型流，主要用于 `model_chat` 和 `model_benchmark`。

## 1.8.0

当前 `models/ryzenai/1.8.0/catalog.json` 覆盖 LLM 和 VLM，共 71 个模型：

- `hybrid`：21 个
- `npu_16k`：25 个
- `npu_4k`：25 个

按模型类型：

- LLM：68 个，声明为 `model_type: llm`，支持 `model_chat` 和 `model_benchmark`。
- VLM：3 个，声明为 `model_type: vlm`，支持 `vlm_run` 和 `vlm_benchmark`。

当前 VLM 模型：

- `amd/Gemma-3-4b_rai_1.8.0_npu_16K`
- `amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K`
- `amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K`

1.8 LLM 和 VLM 均从 dashboard 按模型能力自动匹配 runner：功能测试走 `model_chat` / `vlm_run`，性能测试走 `model_benchmark` / `vlm_benchmark`。

## 下载规则

模型默认下载到：

```text
models/ryzenai/<version>/<repo-id>
```

其中 `/` 会替换成 `__`。

示例：

```text
models/ryzenai/1.8.0/amd__Qwen3-VL-4B-Instruct
```

## 版本兼容

不同 RyzenAI SDK 版本的模型不应混用。测试结果会记录 SDK version 和模型 repo，避免不同版本结果混在一起。

