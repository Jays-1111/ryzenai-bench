# SDK 设置指南

## SDK 检测逻辑

工具会按 SDK 配置检测候选路径。当前内置版本：

- `1.7.1`
- `1.8.0`

配置文件位于：

```text
configs/sdk/ryzenai-<version>.json
```

检测内容包括：

- SDK 安装路径是否存在。
- `LLM/example` 是否存在。
- runner 是否存在，例如 `model_chat.py`、`model_benchmark.exe`、`vlm_run.py`。
- 项目内组件目录是否包含 `component_manifest.json`。
- 本地安装包目录是否存在。

## 本地安装包

如果目标机器没有安装 SDK，可以把安装包放到：

```text
installers/ryzenai/<version>/
```

示例：

```text
installers/ryzenai/1.8.0/RyzenAI-1.8.0.msi
```

dashboard 会显示发现的安装包。首期脚本只负责发现和提示，不强制静默安装。

## 项目内 SDK 组件

组件目录示例：

```text
components/ryzenai/1.7.1/component_manifest.json
components/ryzenai/1.7.1/sdk/
```

`component_manifest.json` 中的 `sdk_dir` 会被优先识别为真实 SDK 根目录。

## 导入已安装 SDK

如果目标机器已经安装或下载了完整 SDK，可以用脚本把测试所需的 SDK 子集导入项目目录：

```powershell
.\scripts\import_sdk.ps1 -Version 1.8.0 -SdkDir "C:\Program Files\RyzenAI\1.8.0"
```

这会生成：

```text
components/ryzenai/1.8.0/component_manifest.json
components/ryzenai/1.8.0/sdk/
```

默认复制的内容是测试需要的最小 SDK 子集：

```text
LLM/
quicktest/
deployment/
env.yaml
requirements.txt
*.whl（如果存在）
```

运行时优先从 `components/ryzenai/1.8.0/sdk` 检测 SDK，避免 dashboard 直接依赖系统安装目录。

可选模式：

- `-CreateJunction`：不复制文件，只创建 `components/ryzenai/1.8.0/sdk` junction 指向完整 SDK。
- `-FullCopy`：复制完整 SDK，通常不推荐，除非确实需要完整离线调试。

## 新增 SDK 版本

新增版本时优先添加配置文件：

```text
configs/sdk/ryzenai-1.9.0.json
```

然后添加对应 catalog：

```text
models/ryzenai/1.9.0/catalog.json
```

最后运行：

```powershell
.\scripts\bootstrap.ps1 -SdkVersion 1.9.0
python -m unittest discover -s tests -v
```

