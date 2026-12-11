param(
    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$OutputDir = "dist",
    [string]$PackageName = "ryzenai-bench-bundle",
    [string]$SdkRoot = "C:\Program Files\RyzenAI"
)

$ErrorActionPreference = "Stop"

$project = Resolve-Path $ProjectRoot
$dist = Join-Path $project $OutputDir
$stage = Join-Path $dist "_stage"
$zipPath = Join-Path $dist "$PackageName.zip"

if (Test-Path $stage) {
    Remove-Item $stage -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $stage | Out-Null
New-Item -ItemType Directory -Force -Path $dist | Out-Null

$include = @(
    "rai_bench",
    "assets",
    "configs",
    "components\ryzenai\README.md",
    "docs",
    "installers\README.md",
    "llm_performance_dashboard",
    "models\ryzenai\1.7.1\catalog.json",
    "models\ryzenai\1.7.1\catalog.md",
    "models\ryzenai\1.8.0\catalog.json",
    "models\ryzenai\1.8.0\catalog.md",
    "models\ryzenai\1.9.0\catalog.json",
    "models\ryzenai\1.9.0\catalog.md",
    "samples",
    "scripts",
    "tests",
    "README.md",
    "README_LOCAL_DEMO.md",
    "VERIFY.ps1",
    "requirements-download.txt"
)

foreach ($item in $include) {
    $source = Join-Path $project $item
    if (-not (Test-Path $source)) {
        continue
    }
    $target = Join-Path $stage $item
    $parent = Split-Path $target -Parent
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    if ((Get-Item $source).PSIsContainer) {
        & robocopy $source $target /E /XD __pycache__ .git python_env dist /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) {
            throw "robocopy failed for $item with $LASTEXITCODE"
        }
    } else {
        Copy-Item $source $target -Force
    }
}

Get-ChildItem -LiteralPath $project -File -Filter *.md | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stage $_.Name) -Force
}

# Runtime files measured while model_benchmark.exe ran on NPU.
# 1.8.0: Qwen2.5-1.5B, 128/32. 1.7.1: Llama-3.2-1B, prompt file + 128/16.
# 1.9.0: start from the 1.8.0 NPU set; re-measure after first successful 1.9 run.
# xrt_coreutil.dll comes from the installed NPU driver, not the SDK tree.
$runtime = [ordered]@{
    "1.9.0" = @(
        "dyn_bins.dll",
        "dyn_dispatch_core.dll",
        "onnxruntime-genai.dll",
        "onnxruntime.dll",
        "onnxruntime_providers_ryzenai.dll",
        "onnxruntime_providers_shared.dll",
        "ryzen_mm.dll",
        "DirectML.dll"
    )
    "1.8.0" = @(
        "dyn_bins.dll",
        "dyn_dispatch_core.dll",
        "onnxruntime-genai.dll",
        "onnxruntime.dll",
        "onnxruntime_providers_ryzenai.dll",
        "onnxruntime_providers_shared.dll",
        "ryzen_mm.dll"
    )
    "1.7.1" = @(
        "dyn_bins.dll",
        "dyn_dispatch_core.dll",
        "onnxruntime-genai.dll",
        "onnxruntime.dll",
        "onnxruntime_providers_ryzenai.dll",
        "onnxruntime_providers_shared.dll",
        "ryzen_mm.dll",
        "DirectML.dll",
        "onnx_custom_ops.dll"
    )
}

foreach ($version in $runtime.Keys) {
    $source = Join-Path $SdkRoot $version
    $llmSource = Join-Path $source "LLM"
    if (-not (Test-Path (Join-Path $llmSource "example\model_benchmark.exe"))) {
        $alt = Join-Path $project "components\ryzenai\$version\sdk"
        if (Test-Path (Join-Path $alt "LLM\example\model_benchmark.exe")) {
            $source = $alt
            $llmSource = Join-Path $source "LLM"
            Write-Host "Using project SDK copy for $version : $source"
        } else {
            throw "SDK runtime not found: $llmSource"
        }
    }
    $sdkDest = Join-Path $stage "components\ryzenai\$version\sdk"
    New-Item -ItemType Directory -Force -Path (Join-Path $sdkDest "deployment") | Out-Null
    Write-Host "Copying SDK $version runtime from $source"
    & robocopy $llmSource (Join-Path $sdkDest "LLM") /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed for LLM $version with $LASTEXITCODE"
    }
    $copied = @("LLM")
    foreach ($dll in $runtime[$version]) {
        $dllSource = Join-Path $source "deployment\$dll"
        if (-not (Test-Path $dllSource)) {
            throw "Required runtime DLL missing: $dllSource"
        }
        Copy-Item $dllSource (Join-Path $sdkDest "deployment\$dll") -Force
        $copied += "deployment/$dll"
    }
    $manifest = [ordered]@{
        component_type = "ryzenai-sdk"
        version = $version
        sdk_dir = "components/ryzenai/$version/sdk"
        source_sdk_dir = "components/ryzenai/$version/sdk"
        mode = "runtime_copy"
        copied_entries = $copied
        imported_at = (Get-Date).ToString("o")
    }
    $manifestPath = Join-Path $stage "components\ryzenai\$version\component_manifest.json"
    $manifest | ConvertTo-Json -Depth 5 | Set-Content -Path $manifestPath -Encoding UTF8
}

if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}
Write-Host "Archiving $zipPath"
Push-Location $stage
try {
    & tar.exe -a -cf $zipPath *
    if ($LASTEXITCODE -ne 0) {
        throw "tar failed with $LASTEXITCODE"
    }
} finally {
    Pop-Location
}
Remove-Item $stage -Recurse -Force

Write-Host "Package written: $zipPath"
