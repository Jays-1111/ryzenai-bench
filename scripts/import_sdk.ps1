param(
    [Parameter(Mandatory = $true)]
    [string]$Version,

    [Parameter(Mandatory = $true)]
    [string]$SdkDir,

    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,

    [switch]$CreateJunction,

    [switch]$Copy,

    [switch]$FullCopy
)

$ErrorActionPreference = "Stop"

$sdkPath = (Resolve-Path $SdkDir).Path
$componentDir = Join-Path $ProjectRoot "components\ryzenai\$Version"
$componentSdkDir = Join-Path $componentDir "sdk"
$manifestPath = Join-Path $componentDir "component_manifest.json"

if (-not (Test-Path (Join-Path $sdkPath "LLM\example"))) {
    throw "SDK directory does not contain LLM\example: $sdkPath"
}

New-Item -ItemType Directory -Force -Path $componentDir | Out-Null

if (Test-Path $componentSdkDir) {
    Remove-Item $componentSdkDir -Recurse -Force
}
$registeredSdkDir = "components\ryzenai\$Version\sdk"
$copiedEntries = @()

if ($CreateJunction) {
    cmd /c mklink /J "$componentSdkDir" "$sdkPath" | Out-Null
    $mode = "junction"
} else {
    New-Item -ItemType Directory -Force -Path $componentSdkDir | Out-Null
    if ($FullCopy) {
        Get-ChildItem -Force -Path $sdkPath | Copy-Item -Destination $componentSdkDir -Recurse -Force
        $mode = "full_copy"
        $copiedEntries = @("*")
    } else {
        $requiredDirs = @("LLM", "quicktest", "deployment")
        foreach ($dir in $requiredDirs) {
            $source = Join-Path $sdkPath $dir
            if (Test-Path $source) {
                Copy-Item -Path $source -Destination (Join-Path $componentSdkDir $dir) -Recurse -Force
                $copiedEntries += $dir
            }
        }

        $optionalFiles = @(
            "env.yaml",
            "requirements.txt",
            "onnxruntime_genai_directml_ryzenai-0.11.2-cp312-cp312-win_amd64.whl",
            "model_generate-1.7.1-py3-none-any.whl"
        )
        foreach ($file in $optionalFiles) {
            $source = Join-Path $sdkPath $file
            if (Test-Path $source) {
                Copy-Item -Path $source -Destination (Join-Path $componentSdkDir $file) -Force
                $copiedEntries += $file
            }
        }
        $mode = "partial_copy"
    }
}

$manifest = [ordered]@{
    component_type = "ryzenai-sdk"
    version = $Version
    sdk_dir = $registeredSdkDir
    source_sdk_dir = $sdkPath
    mode = $mode
    copied_entries = $copiedEntries
    imported_at = (Get-Date).ToString("o")
}

$manifest | ConvertTo-Json -Depth 5 | Set-Content -Path $manifestPath -Encoding UTF8

Write-Host "SDK registered:"
Write-Host "  Version:  $Version"
Write-Host "  Mode:     $mode"
Write-Host "  SDK dir:  $registeredSdkDir"
Write-Host "  Source:   $sdkPath"
if ($copiedEntries.Count -gt 0) {
    Write-Host "  Copied:   $($copiedEntries -join ', ')"
}
Write-Host "  Manifest: $manifestPath"
