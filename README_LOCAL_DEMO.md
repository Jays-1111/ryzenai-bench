# RyzenAI OGA Benchmark 本地复现与演示

这是早期 1.7.1 本地复现和演示文档，保留用于理解 demo、preflight、storage/reporting 和原始 batch 路径。当前主线入口是根目录 `README.md`、`docs/QUICKSTART.md` 和 dashboard。

如果只是想直接使用当前 Python OGA 批量测试路径，优先阅读根目录：

```text
README.md
```

完整命令和调用流程见：

```text
docs/RYZENAI_BATCH_TEST_GUIDE.md
```

## 已实现内容

- `rai_bench/config.py`：SDK、模型、benchmark case、host profile 的 manifest schema 和校验。
- `rai_bench/preflight.py`：Windows/RyzenAI 预检规则，包括 STX/KRK/PHX/HPT APU 识别和 NPU driver 最低版本判断。
- `rai_bench/runners.py`：`model_chat.py`、`model_benchmark.exe`、`vlm_run.py`、`vlm_benchmark.py` 命令构造、stdout 性能指标解析、错误分类。
- `rai_bench/storage.py`：JSONL 原始结果、SQLite 分析库、artifact 日志路径布局。
- `rai_bench/reporting.py`：按 baseline 进行性能变化计算，并输出 Markdown/CSV 报告。
- `rai_bench/demo.py`：不依赖真实硬件的本地演示数据生成器。
- `rai_bench/execution.py`：真实命令执行层，负责调用 runner、解析结果、写 stdout/stderr、JSONL 和 SQLite。
- `rai_bench/real_171.py`：RyzenAI 1.7.1 真实 smoke 入口，自动发现本机 RyzenAI OGA 模型并调用 `ryzen-ai-1.7.1` Conda 环境。
- `rai_bench/dashboard_server.py`：当前 dashboard API、任务队列、串行批量执行、结果历史和事件日志。
- `rai_bench/components.py`：项目内 SDK 组件仓库导入和版本解析逻辑。
- `configs/`：SDK、模型、benchmark、host 的示例配置。

批量测试、Python OGA runner 命令、检测/预览/测试流程，以及 C++ OGA benchmark 补齐计划见：

```text
docs/RYZENAI_BATCH_TEST_GUIDE.md
```

## 环境要求

- Python 3.12。
- 不需要安装 `pytest`，测试使用 Python 标准库 `unittest`。
- 运行 demo 不需要 RyzenAI SDK、NPU driver 或模型文件。

## 一键验证

在项目根目录运行：

```powershell
python -m unittest discover -s tests -v
```

预期结果：所有测试通过。

## 生成本地演示结果

```powershell
python -m rai_bench.demo
```

运行后会生成：

- `demo_output/results/raw/demo-run.jsonl`
- `demo_output/results/db/rai_bench.sqlite`
- `demo_output/reports/demo-report.md`
- `demo_output/reports/demo-report.csv`

## 演示讲解顺序

1. 打开 `configs/sdk_versions/ryzenai-1.7.1.json`，说明每个 SDK 版本都有独立 manifest，不把路径和 CLI 参数写死在代码里。
2. 打开 `configs/models/oga_models.example.json`，说明模型按 Hybrid、Token Fusion、Full Fusion 记录兼容 SDK 和上下文限制。
3. 打开 `rai_bench/preflight.py`，说明真实运行前会先检查 Windows、APU、NPU driver、SDK runner 和模型文件。
4. 打开 `rai_bench/runners.py`，说明工具如何生成官方 OGA 命令，并解析 TTFT、prefill TPS、decode TPS、tokens/s、总耗时。
5. 运行 `python -m rai_bench.demo`，展示 JSONL、SQLite、Markdown/CSV 报告的产出。
6. 打开 Cursor Canvas 看板，展示整体流程和模拟结果对比。

## 接入真实 RyzenAI 1.7.1 机器

### 项目内 SDK 组件仓库

为了后续可以在同一个项目里切换不同 RyzenAI SDK 版本，SDK 组件按版本放在：

```text
components/ryzenai/<version>/sdk
```

当前已经从本机安装目录导入 RyzenAI 1.7.1 的必要测试组件：

```text
components/ryzenai/1.7.1/sdk
```

已导入组件包括：

- `LLM`
- `quicktest`
- `deployment`
- `env.yaml`
- `requirements.txt`
- `onnxruntime_genai_directml_ryzenai-0.11.2-cp312-cp312-win_amd64.whl`
- `model_generate-1.7.1-py3-none-any.whl`

重新导入或更新 1.7.1 组件。当前推荐使用 PowerShell 脚本从完整 SDK 抽取必要子集：

```powershell
.\scripts\import_sdk.ps1 -Version 1.7.1 -SdkDir "C:\Program Files\RyzenAI\1.7.1"
```

旧的 Python 导入入口仍可用于开发调试：

```powershell
python -m rai_bench.components import --version 1.7.1 --source "C:\Program Files\RyzenAI\1.7.1" --project-root "."
```

`rai_bench.real_171` 默认优先使用项目内 `components/ryzenai/1.7.1/sdk`。只有显式传入 `--sdk-dir` 时，才会覆盖项目内组件路径。

本机已经验证过以下真实环境：

- SDK 安装目录：`C:\Program Files\RyzenAI\1.7.1`
- 项目内 SDK 组件目录：`components\ryzenai\1.7.1\sdk`
- Conda 环境：`ryzen-ai-1.7.1`
- NPU：`PCI\VEN_1022&DEV_17F0&REV_11`，识别为 `STX`
- 官方 quicktest：`Test Finished`
- 默认发现模型：Hugging Face cache 中的 `SmolLM-135M-Instruct-onnx-ryzenai-1.7-hybrid`

只做环境和文件预检：

```powershell
python -m rai_bench.real_171 --preflight-only
```

预期输出包含：

```text
Preflight ready: True
Preflight JSON: real_output\artifacts\logs\ryzenai-1.7.1-real-smoke\preflight.json
```

运行真实 OGA smoke：

```powershell
python -m rai_bench.real_171 --runner model_chat --prompt-tokens 64 --output-tokens 16 --timeout-seconds 900 --run-id ryzenai-1.7.1-real-smoke-parser
```

本机实测输出状态为 `pass`，解析到的核心指标：

- `ttft_ms`: `140.0`
- `prefill_tps`: `520.26`
- `decode_tps`: `97.58`
- `total_ms`: `10875.509`

使用项目内 SDK 组件重新运行的 smoke 结果：

- `ttft_ms`: `150.0`
- `prefill_tps`: `486.65`
- `decode_tps`: `92.19`
- `total_ms`: `11373.386`

项目内 SDK smoke 产物：

- `real_output/results/raw/project-local-171-smoke.jsonl`
- `real_output/artifacts/logs/project-local-171-smoke/model_chat-attempt-1.stdout.txt`
- `real_output/artifacts/logs/project-local-171-smoke/model_chat-attempt-1.stderr.txt`

真实运行产物：

- `real_output/results/raw/ryzenai-1.7.1-real-smoke-parser.jsonl`
- `real_output/results/db/rai_bench.sqlite`
- `real_output/artifacts/logs/ryzenai-1.7.1-real-smoke-parser/model_chat-attempt-1.stdout.txt`
- `real_output/artifacts/logs/ryzenai-1.7.1-real-smoke-parser/model_chat-attempt-1.stderr.txt`

也可以显式指定模型路径：

```powershell
python -m rai_bench.real_171 --model-dir "C:\path\to\model-with-genai-config" --runner model_chat
```

官方 SDK/NPU quicktest 验证命令：

```powershell
$env:RYZEN_AI_INSTALLATION_PATH='C:\Program Files\RyzenAI\1.7.1'
conda run -n ryzen-ai-1.7.1 python "C:\Program Files\RyzenAI\1.7.1\quicktest\quicktest.py"
```
