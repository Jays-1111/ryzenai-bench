# RyzenAI SDK Components

本目录用于登记或导入不同版本的 RyzenAI SDK。

推荐结构：

```text
components/ryzenai/<version>/component_manifest.json
components/ryzenai/<version>/sdk/
```

`component_manifest.json` 中的 `sdk_dir` 指向项目内 SDK 入口。默认导入只复制测试需要的 SDK 子集到 `sdk/`，例如 `LLM/`、`quicktest/` 和 `deployment/`。

导入已有 SDK 示例：

```powershell
.\scripts\import_sdk.ps1 -Version 1.8.0 -SdkDir "C:\Program Files\RyzenAI\1.8.0"
```
