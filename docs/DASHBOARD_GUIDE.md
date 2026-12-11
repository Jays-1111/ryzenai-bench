# Dashboard 使用指南

启动：

```powershell
.\scripts\run_dashboard.ps1
```

默认地址：

```text
http://127.0.0.1:8765
```

## SDK 版本管理

该区域显示每个 SDK 的状态：

- `ready`：SDK 可用，必要 runner 存在。
- `missing`：没有找到 SDK 安装路径。
- `blocked`：找到了 SDK 目录，但必要 runner 缺失。

如果 `1.8.0` 是 `missing`，说明当前机器还没有安装或导入 RyzenAI SDK 1.8.0。

## 模型库

模型库从以下文件读取：

```text
models/ryzenai/<version>/catalog.json
```

选择 SDK 版本后，点击“刷新模型库”即可加载对应版本模型。

模型库支持按以下条件过滤：

- 模型类型：LLM / VLM
- 下载状态：已下载 / 未下载
- 可测试状态：可测试 / 不可测试
- 关键字：repo、collection 或 runner 名称

## 启动测试

单模型测试：

1. 选择 SDK。
2. 选择测试类型：`性能测试` 或 `功能测试`。
3. 选择 Profile，或手动调整 `Prompt(-l)`、`Output(-g)`、`Repeats(-r)`、`Warmups(-w)`。
4. 输入模型 repo id、Hugging Face URL，或选择模型库中的模型。
5. 点击“直接测试”或“下载并测试”。

默认 Profile：

- `debug`：`-l 1024 -g 128 -r 1 -w 1`，用于快速验证流程。
- `standard`：`-l 1024 -g 128 -r 5 -w 1`，用于较稳定的常规性能数据。
- `long-context`：`-l 16000 -g 128 -r 3 -w 1`，用于 Token Fusion/Hybrid 长上下文模型。

LLM 性能测试使用 C++ `model_benchmark.exe`，通过 wrapper 准备 SDK `deployment` 依赖，并只使用 `-l/-g/-r/-w`。LLM 功能验证使用 `model_chat.py`。VLM 功能验证使用 `vlm_run.py`，VLM 性能测试使用 `vlm_benchmark.py`。

批量测试：

1. 刷新模型库。
2. 使用模型类型、下载状态、可测试状态或关键字过滤。
3. 勾选模型。
4. 点击“批量下载并测试所选模型”。

批量任务按串行队列执行。一个模型完成后才开始下一个模型，避免性能测试互相干扰。

任务状态区会显示 queued/running/completed/failed/cancelled 等状态。批量任务会显示状态汇总，运行中任务可以点击“停止任务”取消。

## 结果

结果来自 SQLite 历史记录：

```text
outputs/real/results/db/rai_bench.sqlite
```

如果使用旧命令，也可能在：

```text
real_output/results/db/rai_bench.sqlite
```

结果表字段说明：

- `TTFT(s)`：首 token 时间。
- `Token/s`：decode tokens/s，优先使用 runner 输出。
- `E2E(s)`：端到端生成时间。
- `Memory(GB)`：优先使用 C++ benchmark 的 `Peak working set size`，否则使用进程采样兜底。

任务卡中会显示 stdout/stderr artifact 路径，failed 任务优先查看 stderr。

dashboard 会同时写三类全流程日志：

```text
outputs/real/events/dashboard.jsonl
outputs/real/logs/dashboard-flow.log
outputs/real/logs/jobs/<job_id>.flow.log
```

- `dashboard.jsonl`：结构化事件日志，适合机器读取和后续分析。
- `dashboard-flow.log`：人类可读全流程日志，覆盖页面访问、前端点击、API 请求/响应、任务阶段、runner 输出、结果写入和错误。
- `jobs/<job_id>.flow.log`：单任务调用链，适合定位某次测试从创建到完成的完整过程。

页面中的“全流程日志”区域会显示这些路径。

调试 runner 时重点搜索：

```text
command_start
command_finish
```

`command_start` 会写出实际入口脚本或 exe、完整 argv、cwd、timeout 和 conda env，例如 `model_benchmark_wrapper.py`、`model_chat.py`、`vlm_run.py` 或 `vlm_benchmark.py`。

## CLI

统一 CLI 可用于无界面检查：

```powershell
python -m rai_bench.cli env --sdk-version 1.8.0
python -m rai_bench.cli models --sdk-version 1.8.0 --prompt-tokens 1024 --output-tokens 128
python -m rai_bench.cli compat
```

