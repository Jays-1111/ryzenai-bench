# 新人快速开始

这份文档用于帮助第一次接触项目的人在 10 到 20 分钟内理解项目用途、目录结构和最常用操作。

## 这个项目做什么

RyzenAI Bench 是一个 Windows 本地自动化测试平台，用来验证 RyzenAI SDK 上的 LLM/VLM 模型。

核心能力：

- 自动检测 RyzenAI SDK `1.7.1` / `1.8.0` 是否可用。
- 管理不同 SDK 版本的模型 catalog。
- 下载或复用本地模型。
- 自动选择功能验证或性能测试 runner。
- 在 dashboard 中查看任务状态、日志、性能指标和历史结果。

## 你需要先知道的概念

- `SDK`：RyzenAI SDK 安装目录，项目优先使用 `components/ryzenai/<version>/sdk` 这个项目内入口。
- `model catalog`：模型清单，位于 `models/ryzenai/<version>/catalog.json`。
- `功能测试`：验证模型能否正常跑通。
- `性能测试`：采集 TTFT、Token/s、E2E、Memory 等指标。
- `runner`：实际执行测试的脚本或程序。

常用 runner：

- LLM 功能测试：`model_chat.py`
- LLM 性能测试：`model_benchmark.exe`，由 `rai_bench/model_benchmark_wrapper.py` 启动
- VLM 功能测试：`vlm_run.py`
- VLM 性能测试：`vlm_benchmark.py`

## 目录速览

```text
configs/       SDK 和 suite 配置
models/        模型 catalog 和下载目录
components/    项目内 SDK 子集和组件 manifest
assets/        prompt、图片、视频测试资产
outputs/       推荐运行输出目录
docs/          使用和开发文档
scripts/       常用启动、导入、打包脚本
rai_bench/     Python 源码
tests/         自动化测试
```

## 第一次运行

在项目根目录打开 PowerShell：

```powershell
cd C:\sj\RyzenAI\RAI171_agent
```

检查环境：

```powershell
.\scripts\bootstrap.ps1
```

启动 dashboard：

```powershell
.\scripts\run_dashboard.ps1
```

浏览器打开：

```text
http://127.0.0.1:8765
```

## 推荐的 1.8 快速验证流程

1. 在 dashboard 中选择 SDK `1.8.0`。
2. 点击“刷新环境检测”和“刷新模型库”。
3. 测试类型选择“性能测试”。
4. Profile 选择 `debug`。
5. 选择或输入 LLM 模型，例如 `amd/Qwen3-1.7B_rai_1.8.0_npu_16K`。
6. 点击“直接测试”或“下载并测试”。
7. 在任务状态里确认日志出现类似：

```text
model_benchmark_wrapper.py ... -l 1024 -g 128 -r 1 -w 1
```

完成后查看结果表：

- `TTFT(s)`：首 token 时间
- `Token/s`：decode token 速度
- `E2E(s)`：端到端耗时
- `Memory(GB)`：优先来自 `Peak working set size`

如果要排查完整调用链，查看 dashboard 的“全流程日志”区域，或直接打开：

```text
outputs/real/logs/dashboard-flow.log
outputs/real/logs/jobs/<job_id>.flow.log
outputs/real/events/dashboard.jsonl
```

## 导出标准性能数据

在 dashboard 的“性能结果”区域点击：

- `导出 Summary CSV`：给内部性能看板默认使用。
- `导出 Raw CSV`：保留每一次测试 attempt，用于调试和回归分析。
- `导出 Customer JSON`：生成客户报告候选数据。

文件会写入：

```text
outputs/real/exports/
```

转换给 `llm_performance_dashboard` 使用：

```powershell
python .\llm_performance_dashboard\convert_standard_data_to_js.py `
  --input .\outputs\real\exports\performance_standard_v1_summary.csv `
  --output .\llm_performance_dashboard\data.js
```

## 功能测试怎么跑

LLM：

1. 测试类型选择“功能测试”。
2. 选择 LLM 模型。
3. 点击启动测试。
4. 实际 runner 会自动匹配到 `model_chat.py`。

VLM：

1. 测试类型选择“功能测试”。
2. 选择 VLM 模型。
3. 上传图片或填写图片路径。
4. 填写 VLM 文本 prompt。
5. 启动测试。
6. 实际 runner 会自动匹配到 `vlm_run.py`。

## 批量测试

1. 刷新模型库。
2. 用模型类型、下载状态、可测试状态或关键字过滤模型。
3. 勾选模型。
4. 点击“批量下载并测试所选模型”。

批量性能测试会串行执行，一个模型完成后再开始下一个模型，避免资源竞争影响结果。

## CLI 快速检查

检查 SDK：

```powershell
python -m rai_bench.cli env --sdk-version 1.8.0
```

查看模型 catalog：

```powershell
python -m rai_bench.cli models --sdk-version 1.8.0
```

查看兼容矩阵：

```powershell
python -m rai_bench.cli compat
```

规范化 Hugging Face URL：

```powershell
python -m rai_bench.cli parse-model https://huggingface.co/amd/Foo/tree/main
```

## 常见问题

如果 SDK 显示 `missing`：

- 没找到 SDK 安装目录。
- 确认完整 SDK 是否已下载或安装，并用 `.\scripts\import_sdk.ps1 -Version <version> -SdkDir <path>` 抽取测试所需 SDK 子集到 `components/ryzenai/<version>/sdk/`。

如果 SDK 显示 `blocked`：

- 找到了 SDK 目录，但 runner 缺失。
- 重点检查 `LLM/example/model_chat.py`、`model_benchmark.exe`、`LLM/example/vlm/vlm_run.py`。

如果性能测试出现 `--prompt_file`：

- 说明服务可能还在使用旧进程。
- 停止 dashboard，重新运行 `.\scripts\run_dashboard.ps1`，然后浏览器强刷。

如果模型显示未下载：

- 确认本地模型目录下有 `genai_config.json`。
- 点击“刷新模型库”。

## 开发者验证

改代码后运行：

```powershell
python -m unittest discover -s tests -v
```

当前核心文档入口：

- `README.md`
- `docs/DASHBOARD_GUIDE.md`
- `docs/TROUBLESHOOTING.md`
- `docs/SDK_SETUP.md`
- `docs/MODEL_CATALOG.md`
- `docs/ARCHITECTURE.md`
