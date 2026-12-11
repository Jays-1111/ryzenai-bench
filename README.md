# RyzenAI Bench

Windows 本地 RyzenAI LLM/VLM 自动化测试平台：检测 SDK、管理模型 catalog、下载模型、跑功能/性能测试，并通过 Dashboard 展示实时任务与历史结果。

本仓库是面向 GitHub 的源码与运行时子集，**不包含**：

- 模型权重（`models/` 仅保留 `catalog.json`）
- RyzenAI 安装包 / 完整 SDK 解压树
- 本地 `dist/*.zip`、`outputs/` 运行产物、`python_env/`

**包含**：

- `rai_bench/` 源码、Dashboard 静态页、单测与脚本
- 各 SDK 版本模型 catalog
- `components/ryzenai/<ver>/sdk/LLM` runner（含 `model_benchmark.exe`）
- 体积 &lt; 100MB 的 deployment DLL（可直接提交 GitHub）
- 文档与 `使用说明.md`

> 超过 GitHub 普通文件限制的 `dyn_bins.dll`（~1.3GB）与 `dyn_dispatch_core.dll`（~162MB）默认不入库，见 [`components/ryzenai/LARGE_DLLS.md`](components/ryzenai/LARGE_DLLS.md)。

## 当前支持

- RyzenAI SDK `1.7.1` / `1.8.0` / `1.9.0`（本仓库默认带有 `1.9.0` 运行时子集）
- `model_chat.py`、`model_benchmark.exe`、VLM `vlm_run` / `vlm_benchmark`
- 多参数组（1K/2K/4K/8K/16K）串行批量、任务取消、结果分页与导出
- SQLite / JSONL / CSV / Dashboard 数据导出

## 快速开始

### 1. 环境

- Windows + AMD NPU 驱动（提供 `xrt_coreutil.dll`）
- Python 3.12（推荐 `.venv`）

```powershell
pip install uv
uv venv .venv --python 3.12
.\.venv\Scripts\Activate.ps1
pip install -r requirements-download.txt
```

### 2. 补齐大体积 runtime DLL

从本机已安装的 RyzenAI SDK 导入（推荐）：

```powershell
.\scripts\import_sdk.ps1 -Version 1.9.0 -SdkDir "C:\Program Files\RyzenAI\1.9.0" -Copy
```

或只把下面两个文件拷到 `components\ryzenai\1.9.0\sdk\deployment\`：

- `dyn_bins.dll`
- `dyn_dispatch_core.dll`

### 3. 启动 Dashboard

```powershell
.\scripts\run_dashboard.ps1
```

打开 [http://127.0.0.1:8765](http://127.0.0.1:8765)

### 4. 验证

```powershell
.\VERIFY.ps1
python -m unittest discover -s tests -v
```

## 目录结构

```text
configs/                    SDK / suite 配置
components/ryzenai/         已导入的 SDK 运行时子集（LLM + DLL）
models/ryzenai/<ver>/       仅 catalog（权重由 Dashboard 下载）
installers/                 本地安装包占位（勿提交大文件）
rai_bench/                  Python 源码 + Dashboard 静态资源
scripts/                    启动 / 打包 / 导入 SDK
tests/                      单元测试
docs/                       用户与开发文档
outputs/                    运行输出（gitignore）
```

## 从本机构建干净仓库副本

若你在完整 `RAI171_portable` 工作区里，可重新生成 GitHub 友好目录：

```powershell
.\scripts\prepare_github_repo.ps1
# 输出默认到同级目录 ..\ryzenai-bench
```

离线 zip（仍可含大 DLL，不面向 Git 提交）：

```powershell
.\scripts\package_bundle.ps1
```

## 文档

- `使用说明.md`：移植机使用说明
- `docs/QUICKSTART.md`：快速开始
- `docs/DASHBOARD_GUIDE.md`：Dashboard
- `docs/SDK_SETUP.md`：SDK 导入
- `docs/TROUBLESHOOTING.md`：排障
- `components/ryzenai/LARGE_DLLS.md`：大 DLL 说明

## License

代码与文档按仓库内声明使用。RyzenAI SDK / 模型权重遵循 AMD 与各模型原作者许可；本仓库不重新分发完整 SDK 安装包与模型权重。
