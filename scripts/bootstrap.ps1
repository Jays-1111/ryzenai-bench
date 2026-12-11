param(
    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$SdkVersion = "1.8.0"
)

$ErrorActionPreference = "Stop"

Write-Host "RyzenAI Bench bootstrap"
Write-Host "Project root: $ProjectRoot"
Write-Host "SDK version:  $SdkVersion"

Push-Location $ProjectRoot
try {
    python -c "import json; from pathlib import Path; from rai_bench.sdk_registry import load_sdk_registry, get_sdk_descriptor; from rai_bench.sdk_manager import detect_sdk; root=Path(r'$ProjectRoot'); print(json.dumps([detect_sdk(root, d).to_dict() for d in load_sdk_registry(root).values()], indent=2))"

    $installerDir = Join-Path $ProjectRoot "installers\ryzenai\$SdkVersion"
    if (Test-Path $installerDir) {
        Write-Host "Installer directory: $installerDir"
        Get-ChildItem $installerDir -File | Where-Object { $_.Extension -in @(".msi", ".exe") } | ForEach-Object {
            Write-Host "Found installer: $($_.FullName)"
        }
    } else {
        Write-Host "Installer directory not found: $installerDir"
    }

    Write-Host "Bootstrap check complete."
} finally {
    Pop-Location
}
