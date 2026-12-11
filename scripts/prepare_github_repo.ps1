param(
    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$OutputRoot = (Join-Path (Split-Path (Resolve-Path "$PSScriptRoot\..").Path -Parent) "ryzenai-bench"),
    [switch]$IncludeLargeDlls
)

$ErrorActionPreference = "Stop"

$project = (Resolve-Path $ProjectRoot).Path
if (Test-Path $OutputRoot) {
    Remove-Item $OutputRoot -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null

Write-Host "Preparing GitHub repo at $OutputRoot"

$copyTrees = @(
    "rai_bench",
    "assets",
    "configs",
    "docs",
    "llm_performance_dashboard",
    "samples",
    "scripts",
    "tests"
)

foreach ($item in $copyTrees) {
    $source = Join-Path $project $item
    if (-not (Test-Path $source)) { continue }
    $target = Join-Path $OutputRoot $item
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    & robocopy $source $target /E /XD __pycache__ .git .pytest_cache /XF *.pyc /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed for $item with $LASTEXITCODE"
    }
}

# Root docs / entrypoints
@(
    "README.md",
    "README_LOCAL_DEMO.md",
    "使用说明.md",
    "VERIFY.ps1",
    "requirements-download.txt"
) | ForEach-Object {
    $source = Join-Path $project $_
    if (Test-Path $source) {
        Copy-Item $source (Join-Path $OutputRoot $_) -Force
    }
}

# Catalogs only (no model weights)
$catalogFiles = @(
    "models\ryzenai\1.7.1\catalog.json",
    "models\ryzenai\1.7.1\catalog.md",
    "models\ryzenai\1.8.0\catalog.json",
    "models\ryzenai\1.8.0\catalog.md",
    "models\ryzenai\1.9.0\catalog.json",
    "models\ryzenai\1.9.0\catalog.md"
)
foreach ($rel in $catalogFiles) {
    $source = Join-Path $project $rel
    if (-not (Test-Path $source)) { continue }
    $target = Join-Path $OutputRoot $rel
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    Copy-Item $source $target -Force
}

# Placeholder READMEs for ignored heavy dirs
New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "installers\ryzenai") | Out-Null
Copy-Item (Join-Path $project "installers\README.md") (Join-Path $OutputRoot "installers\README.md") -Force
New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "components\ryzenai") | Out-Null
Copy-Item (Join-Path $project "components\ryzenai\README.md") (Join-Path $OutputRoot "components\ryzenai\README.md") -Force
New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "outputs") | Out-Null
Set-Content -Path (Join-Path $OutputRoot "outputs\.gitkeep") -Value "" -Encoding UTF8

# Runtime subset: LLM runners + deployment DLLs (optionally exclude GitHub-oversized files)
$runtimeDlls = @(
    "DirectML.dll",
    "dyn_bins.dll",
    "dyn_dispatch_core.dll",
    "onnxruntime-genai.dll",
    "onnxruntime.dll",
    "onnxruntime_providers_ryzenai.dll",
    "onnxruntime_providers_shared.dll",
    "ryzen_mm.dll"
)
$maxGithubFileBytes = 95MB
$skippedLarge = @()

$versions = Get-ChildItem (Join-Path $project "components\ryzenai") -Directory | Select-Object -ExpandProperty Name
foreach ($version in $versions) {
    $sourceSdk = Join-Path $project "components\ryzenai\$version\sdk"
    if (-not (Test-Path (Join-Path $sourceSdk "LLM\example\model_benchmark.exe"))) {
        Write-Host "Skip SDK $version (no local runtime copy)"
        continue
    }
    $destSdk = Join-Path $OutputRoot "components\ryzenai\$version\sdk"
    New-Item -ItemType Directory -Force -Path (Join-Path $destSdk "deployment") | Out-Null
    & robocopy (Join-Path $sourceSdk "LLM") (Join-Path $destSdk "LLM") /E /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed for LLM $version with $LASTEXITCODE"
    }
    $copied = @("LLM")
    foreach ($dll in $runtimeDlls) {
        $dllSource = Join-Path $sourceSdk "deployment\$dll"
        if (-not (Test-Path $dllSource)) { continue }
        $size = (Get-Item $dllSource).Length
        if (-not $IncludeLargeDlls -and $size -ge $maxGithubFileBytes) {
            $skippedLarge += "components/ryzenai/$version/sdk/deployment/$dll ($([math]::Round($size/1MB,1)) MB)"
            continue
        }
        Copy-Item $dllSource (Join-Path $destSdk "deployment\$dll") -Force
        $copied += "deployment/$dll"
    }
    $manifest = [ordered]@{
        component_type = "ryzenai-sdk"
        version = $version
        sdk_dir = "components/ryzenai/$version/sdk"
        source_sdk_dir = "components/ryzenai/$version/sdk"
        mode = "github_runtime_copy"
        copied_entries = $copied
        skipped_large_dlls = $skippedLarge
        imported_at = (Get-Date).ToString("o")
    }
    $manifestPath = Join-Path $OutputRoot "components\ryzenai\$version\component_manifest.json"
    $manifest | ConvertTo-Json -Depth 5 | Set-Content -Path $manifestPath -Encoding UTF8
    Write-Host "Copied runtime subset for $version"
}

# .gitignore
$gitignore = @"
# Local Python / caches
.venv/
python_env/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
*.egg-info/

# Local secrets / editor
.env
.env.*
.idea/
.vscode/
*.swp

# Heavy local artifacts (never commit)
models/ryzenai/**/
!models/ryzenai/*/catalog.json
!models/ryzenai/*/catalog.md
outputs/**
!outputs/.gitkeep
dist/
_sdk190_extract/
*.zip
*.msi
*.7z

# Installer binaries (keep README only)
installers/ryzenai/**/*
!installers/README.md
!installers/ryzenai/

# Oversized runtime DLLs (fetch via import_sdk.ps1)
components/ryzenai/**/deployment/dyn_bins.dll
components/ryzenai/**/deployment/dyn_dispatch_core.dll

# OS junk
Thumbs.db
Desktop.ini
"@
Set-Content -Path (Join-Path $OutputRoot ".gitignore") -Value $gitignore.Trim() -Encoding UTF8

# Keep placeholder for missing large DLLs
$note = @"
# Large runtime DLLs

GitHub rejects files over ~100 MB without Git LFS. These required DLLs are therefore
not committed by default:

- ``dyn_bins.dll`` (~1.3 GB)
- ``dyn_dispatch_core.dll`` (~162 MB)

After cloning, import them from a local RyzenAI SDK install:

```powershell
.\scripts\import_sdk.ps1 -Version 1.9.0 -SdkDir "C:\Program Files\RyzenAI\1.9.0" -Copy
```

Or copy only the two files into ``components\ryzenai\<version>\sdk\deployment\``.
"@
Set-Content -Path (Join-Path $OutputRoot "components\ryzenai\LARGE_DLLS.md") -Value $note.Trim() -Encoding UTF8

Write-Host ""
Write-Host "Done. Skipped large DLLs:"
$skippedLarge | ForEach-Object { Write-Host "  - $_" }
Write-Host "Output: $OutputRoot"
