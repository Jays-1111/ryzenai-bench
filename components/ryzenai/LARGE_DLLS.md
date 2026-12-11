# Large runtime DLLs

GitHub rejects files over ~100 MB without Git LFS. These required DLLs are therefore
not committed by default:

- `dyn_bins.dll` (~1.3 GB)
- `dyn_dispatch_core.dll` (~162 MB)

After cloning, import them from a local RyzenAI SDK install:

`powershell
.\scripts\import_sdk.ps1 -Version 1.9.0 -SdkDir "C:\Program Files\RyzenAI\1.9.0" -Copy
`

Or copy only the two files into `components\ryzenai\<version>\sdk\deployment\`.
