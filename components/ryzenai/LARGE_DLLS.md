# Large runtime DLLs

GitHub 源码仓无法直接提交超过约 100MB 的文件。下面两个 DLL 对 NPU 推理是必需的，因此单独提供：

- `dyn_bins.dll`（约 1.3 GB）
- `dyn_dispatch_core.dll`（约 162 MB）

## 推荐：一键获取

在仓库根目录执行：

```powershell
.\scripts\fetch_runtime_dlls.ps1
```

脚本顺序：

1. 若本机已有 `C:\Program Files\RyzenAI\1.9.0`（或你用 `-SdkDir` 指定），直接拷贝  
2. 否则从 GitHub Release [`runtime-1.9.0`](https://github.com/Jays-1111/ryzenai-bench/releases/tag/runtime-1.9.0) 下载 `ryzenai-1.9.0-runtime-dlls.zip`  
3. 解压到 `components\ryzenai\1.9.0\sdk\deployment\`

## 手动方式

1. 安装官方 RyzenAI 1.9.0 SDK  
2. 执行：

```powershell
.\scripts\import_sdk.ps1 -Version 1.9.0 -SdkDir "C:\Program Files\RyzenAI\1.9.0" -Copy
```

或只把上述两个 DLL 拷进 `components\ryzenai\1.9.0\sdk\deployment\`。

## 注意

- 仍需本机安装 AMD NPU 驱动（`xrt_coreutil.dll` 由驱动提供，不在本仓库）  
- 模型权重请用 Dashboard 下载，不要指望 clone 后直接有模型  
