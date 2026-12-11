param(
    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$Version = "1.9.0",
    [string]$Repo = "Jays-1111/ryzenai-bench",
    [string]$Tag = "runtime-1.9.0",
    [string]$SdkDir = ""
)

$ErrorActionPreference = "Stop"
$dest = Join-Path $ProjectRoot "components\ryzenai\$Version\sdk\deployment"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

$needed = @("dyn_bins.dll", "dyn_dispatch_core.dll")
$missing = @()
foreach ($name in $needed) {
    $path = Join-Path $dest $name
    if (-not (Test-Path $path)) {
        $missing += $name
    }
}

if (-not $missing.Count) {
    Write-Host "Runtime DLLs already present in $dest"
    exit 0
}

# Prefer local SDK copy when available.
$sdkCandidates = @()
if ($SdkDir) { $sdkCandidates += $SdkDir }
$sdkCandidates += @(
    "C:\Program Files\RyzenAI\$Version",
    (Join-Path $ProjectRoot "..\RAI171_portable\components\ryzenai\$Version\sdk")
)
foreach ($candidate in $sdkCandidates) {
    if (-not $candidate) { continue }
    $deployment = Join-Path $candidate "deployment"
    if (-not (Test-Path $deployment)) { continue }
    $copied = 0
    foreach ($name in $missing) {
        $src = Join-Path $deployment $name
        if (Test-Path $src) {
            Copy-Item $src (Join-Path $dest $name) -Force
            Write-Host "Copied $name from $deployment"
            $copied += 1
        }
    }
    if ($copied -eq $missing.Count) {
        Write-Host "All missing DLLs restored from local SDK."
        exit 0
    }
    $missing = @($needed | Where-Object { -not (Test-Path (Join-Path $dest $_)) })
}

# Fallback: GitHub Release asset.
$assetName = "ryzenai-$Version-runtime-dlls.zip"
$tmpDir = Join-Path $env:TEMP "ryzenai-bench-runtime"
$zipPath = Join-Path $tmpDir $assetName
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null

Write-Host "Downloading $assetName from GitHub release $Tag ..."
$api = "https://api.github.com/repos/$Repo/releases/tags/$Tag"
$release = Invoke-RestMethod -Uri $api -Headers @{ "User-Agent" = "ryzenai-bench" }
$asset = $release.assets | Where-Object { $_.name -eq $assetName } | Select-Object -First 1
if (-not $asset) {
    throw "Release asset not found: $assetName (tag=$Tag). Install RyzenAI SDK and re-run with -SdkDir, or wait for the runtime release."
}

Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zipPath -UseBasicParsing
Expand-Archive -Path $zipPath -DestinationPath $tmpDir -Force
foreach ($name in $needed) {
    $src = Get-ChildItem $tmpDir -Recurse -Filter $name | Select-Object -First 1
    if (-not $src) {
        throw "Zip missing $name"
    }
    Copy-Item $src.FullName (Join-Path $dest $name) -Force
    Write-Host "Installed $name"
}

Write-Host "Runtime DLLs ready under $dest"
