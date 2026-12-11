# 性能数据标准 Schema v1

本文定义 RyzenAI 自动化测试平台、手工测试记录和 `llm_performance_dashboard` 之间共享的性能数据契约。

目标：

- 自动化测试和手工测试使用同一份 CSV/JSON 字段。
- CSV 可长期作为机器读取接口，不依赖某个前端页面内部结构。
- 看板可继续使用旧 `LLM_DATA.allData`，但通过 adapter 从标准数据转换。

## 文件类型

推荐输出三类文件：

```text
performance_standard_v1_raw.csv
performance_standard_v1_summary.csv
performance_standard_v1_customer.csv
performance_standard_v1_raw.json
performance_standard_v1_summary.json
performance_standard_v1_customer.json
```

- `raw`：每一次测试 attempt 一行，保留完整历史。
- `summary`：每个模型/SDK/runner/profile/token 组合保留最新可用结果。
- `customer`：给客户或外部看板使用的候选结果。没有人工发布流程前，默认等同于 `summary`，但 `published=false`。

## 字段

CSV 字段顺序固定如下：

```text
schema_version
data_source
record_type
created_at
published
sdk_version
oga_version
model_name
base_model
model_type
mode
platform
runner
test_type
profile
status
prompt_tokens
output_tokens
actual_prompt_tokens
actual_output_tokens
repeats
warmups
ttft_s
prefill_tps
decode_tps
e2e_s
memory_gb
run_id
attempt_id
stdout_log
stderr_log
flow_log
notes
```

## 字段语义

- `schema_version`：当前固定为 `1`。
- `data_source`：`automation` 或 `manual`。
- `record_type`：`raw_attempt`、`summary` 或 `customer_report`。
- `created_at`：导出时间，ISO-like 字符串。
- `published`：是否人工确认可发布给客户，`true` / `false`。
- `sdk_version`：RyzenAI SDK 版本，例如 `1.8.0`。
- `oga_version`：OGA 版本，未知可为空。
- `model_name`：完整模型名或 repo 名。
- `base_model`：用于看板聚合的基础模型名。
- `model_type`：`llm` 或 `vlm`。
- `mode`：`NPU` 或 `Hybrid`。
- `platform`：例如 `Strix Point`、`Strix Halo`、`Krackan`。
- `runner`：例如 `model_benchmark`、`model_chat`、`vlm_benchmark`、`vlm_run`。
- `test_type`：`performance` 或 `functional`。
- `profile`：例如 `debug`、`standard`、`long-context`、`custom`。
- `status`：`pass`、`fail`、`blocked`、`not_tested`。
- `prompt_tokens` / `output_tokens`：测试配置中的 token 数。
- `actual_prompt_tokens` / `actual_output_tokens`：runner 实际输出中的 token 数。
- `repeats` / `warmups`：benchmark 迭代参数，未知可为空。
- `ttft_s`：首 token 时间，单位秒。
- `prefill_tps`：prefill tokens/s。
- `decode_tps`：decode tokens/s。
- `e2e_s`：端到端生成耗时，单位秒。
- `memory_gb`：内存峰值，单位 GB。
- `run_id` / `attempt_id`：自动化测试追踪 ID。
- `stdout_log` / `stderr_log` / `flow_log`：日志路径。
- `notes`：手工备注或自动化说明。

## 手工数据示例

```csv
schema_version,data_source,record_type,created_at,published,sdk_version,oga_version,model_name,base_model,model_type,mode,platform,runner,test_type,profile,status,prompt_tokens,output_tokens,actual_prompt_tokens,actual_output_tokens,repeats,warmups,ttft_s,prefill_tps,decode_tps,e2e_s,memory_gb,run_id,attempt_id,stdout_log,stderr_log,flow_log,notes
1,manual,raw_attempt,2026-08-10T17:40:00,false,1.8.0,0.14.0,amd/Qwen3-1.7B_rai_1.8.0_npu_16K,Qwen3-1.7B,llm,NPU,Strix Point,model_benchmark,performance,debug,pass,4096,128,4096,128,1,1,3.85,1062.88,16.52,11.54,4.31,,,,,manual smoke
```

## 看板适配

`llm_performance_dashboard` 当前展示模型需要的字段是：

```text
model, baseModel, mode, platform, version, prompt, output, ttft, tokenSpeed, e2e, memory
```

adapter 会从标准字段映射：

- `model_name` -> `model`
- `base_model` -> `baseModel`
- `sdk_version` -> `version`
- `prompt_tokens` -> `prompt`
- `output_tokens` -> `output`
- `ttft_s` -> `ttft`
- `decode_tps` -> `tokenSpeed`
- `e2e_s` -> `e2e`
- `memory_gb` -> `memory`
