# RyzenAI Bench 用户指南

RyzenAI Bench 是一个本地自动化测试工具，用于在 Windows RyzenAI PC 上检测 SDK、下载模型、运行功能验证和性能测试，并通过 dashboard 展示结果。

## 快速开始

在项目根目录运行：

```powershell
.\scripts\bootstrap.ps1
```

启动 dashboard：

```powershell
.\scripts\run_dashboard.ps1
```

打开：

```text
http://127.0.0.1:8765
```

## 推荐流程

1. 打开 dashboard。
2. 点击“刷新 SDK”或“刷新环境检测”。
3. 确认目标 SDK 版本为 `ready`。
4. 选择 SDK 版本。
5. 刷新模型库。
6. 选择测试类型：`功能测试`、`性能测试` 或 `手动选择 Runner`。
7. 选择 Profile：`debug`、`standard` 或 `long-context`。
8. 选择模型，或用模型类型、下载状态、可测试状态和关键字过滤后批量勾选。
9. 启动功能验证或性能测试。
10. 在“任务状态”和“性能结果”查看日志、artifact 路径和指标。

## 测试类型

- `功能测试`：LLM 默认走 `model_chat.py`，VLM 默认走 `vlm_run.py`。
- `性能测试`：LLM 默认走 `model_benchmark.exe`，VLM 默认走 `vlm_benchmark.py`。
- `手动选择 Runner`：用于调试或验证特定 runner。

LLM 性能测试默认只使用 `-l/-g/-r/-w` 参数，不自动混入 prompt file。

## Profile

- `debug`：`Prompt=1024`、`Output=128`、`Repeats=1`、`Warmups=1`，用于快速验证。
- `standard`：`Prompt=1024`、`Output=128`、`Repeats=5`、`Warmups=1`，用于常规性能测试。
- `long-context`：`Prompt=16000`、`Output=128`、`Repeats=3`、`Warmups=1`，用于 16K 长上下文模型。

## SDK 导入

下载或安装完整 RyzenAI SDK 后，用脚本把测试所需的 SDK 子集导入项目目录：

```powershell
.\scripts\import_sdk.ps1 -Version 1.8.0 -SdkDir "C:\Program Files\RyzenAI\1.8.0"
```

默认目标目录：

```text
components/ryzenai/1.8.0/sdk/
```

默认复制 `LLM/`、`quicktest/`、`deployment/` 以及存在的环境文件和 wheel 文件。

## 重要目录

- `configs/sdk/`：SDK 版本配置。
- `configs/suites/`：批量测试 suite。
- `models/ryzenai/<version>/catalog.json`：模型 catalog。
- `installers/ryzenai/<version>/`：本地 SDK 安装包目录。
- `components/ryzenai/<version>/`：导入后的 SDK 必要子集和 manifest。
- `outputs/`：推荐的运行输出目录。
- `real_output/`：历史真实运行输出目录，后续建议迁移到 `outputs/real`。

## 验证项目

```powershell
python -m unittest discover -s tests -v
```

