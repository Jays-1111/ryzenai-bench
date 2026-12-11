# RyzenAI Bench

Windows 本地 RyzenAI LLM/VLM 自动化测试平台：检测 SDK、管理模型 catalog、下载模型、跑功能/性能测试，并通过 Dashboard 展示实时任务与历史结果。

## 别人从 GitHub 下载后怎么用

克隆仓库后，**还缺三样东西**（GitHub 体积限制，不能全塞进源码仓）：

| 缺什么 | 怎么补 |
| --- | --- |
| 大体积 runtime DLL（`dyn_bins.dll` / `dyn_dispatch_core.dll`） | 运行下面的一键脚本（优先本机 SDK，否则下 Release） |
| AMD NPU 驱动 | 目标机器安装 AMD NPU 驱动（提供 `xrt_coreutil.dll`） |
| 模型权重 | Dashboard 里点「下载模型」，或自己放到 `models/ryzenai/<版本>/` |

### 推荐流程（全新机器）

```powershell
git clone https://github.com/Jays-1111/ryzenai-bench.git
cd ryzenai-bench

# 1) Python
pip install uv
uv venv .venv --python 3.12
.\.venv\Scripts\Activate.ps1
pip install -r requirements-download.txt

# 2) 补齐大 DLL（本机有 SDK 会自动拷；没有则从 GitHub Release 下载）
.\scripts\fetch_runtime_dlls.ps1

# 若已安装官方 SDK，也可显式指定：
# .\scripts\fetch_runtime_dlls.ps1 -SdkDir "C:\Program Files\RyzenAI\1.9.0"

# 3) 启动网页
.\scripts\run_dashboard.ps1
```

浏览器打开：http://127.0.0.1:8765

网页里：选 SDK `1.9.0` → 勾选模型 → **先下载** → 再测试。

### 最低机器要求

- Windows + 支持的 AMD NPU（如 STX / KRK）
- 已装 NPU 驱动
- Python 3.12
- 磁盘：模型按需下载（小模型几百 MB，大模型可达 10GB+）

## 本仓库包含 / 不包含

**包含**

- `rai_bench/` 源码、Dashboard、单测、脚本、文档
- 各版本 `catalog.json`
- `1.9.0` 的 `LLM` runner（含 `model_benchmark.exe`）
- 小于 100MB 的 deployment DLL

**不包含**

- 模型权重
- 完整 RyzenAI 安装包 / SDK 解压树
- `dyn_bins.dll`、`dyn_dispatch_core.dll`（改由 [Release `runtime-1.9.0`](https://github.com/Jays-1111/ryzenai-bench/releases/tag/runtime-1.9.0) 提供）

详情见 [`components/ryzenai/LARGE_DLLS.md`](components/ryzenai/LARGE_DLLS.md)。

## 验证

```powershell
.\VERIFY.ps1
python -m unittest discover -s tests -v
```

## 目录结构

```text
configs/                    SDK / suite 配置
components/ryzenai/         运行时子集（LLM + DLL）
models/ryzenai/<ver>/       仅 catalog（权重由 Dashboard 下载）
rai_bench/                  Python 源码 + Dashboard 静态资源
scripts/                    启动 / 拉 DLL / 导入 SDK
tests/                      单元测试
docs/                       用户与开发文档
```

## 文档

- `使用说明.md`：更细的移植机说明
- `docs/QUICKSTART.md` / `docs/DASHBOARD_GUIDE.md` / `docs/SDK_SETUP.md`
- `components/ryzenai/LARGE_DLLS.md`：大 DLL 说明

## License

代码与文档按仓库内声明使用。RyzenAI SDK / 模型权重遵循 AMD 与各模型原作者许可；本仓库不重新分发完整 SDK 安装包与模型权重。大 DLL 仅作为运行时依赖单独通过 Release 分发，使用前请确认你具备相应授权环境（已安装/可使用 RyzenAI）。
