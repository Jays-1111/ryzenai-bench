param(
    [string]$SdkVersion = "1.8.0",
    [string]$SdkDir = ""
)

$ErrorActionPreference = "Stop"
$project = Split-Path $PSScriptRoot -Parent
if (-not $SdkDir) {
    $bundled = Join-Path $project "components\ryzenai\$SdkVersion\sdk"
    if (Test-Path (Join-Path $bundled "requirements.txt")) {
        $SdkDir = $bundled
    } else {
        $SdkDir = "C:\Program Files\RyzenAI\$SdkVersion"
    }
}
$envName = "ryzen-ai-$SdkVersion"
$envDir = Join-Path $project "python_env\$envName"
$python = Join-Path $envDir "Scripts\python.exe"

Write-Host "Creating Python 3.12 environment: $envDir"
py -3.12 -m venv $envDir
& $python -m pip install --upgrade pip

$requirements = Join-Path $SdkDir "requirements.txt"
if (-not (Test-Path $requirements)) {
    throw "SDK requirements.txt not found: $requirements"
}

$missing = @()
Get-Content $requirements | ForEach-Object {
    $name = $_.Trim()
    if (-not $name -or $name.StartsWith("#")) {
        return
    }
    $wheel = Join-Path $SdkDir $name
    if (Test-Path $wheel) {
        & $python -m pip install $wheel
    } else {
        $missing += $name
        Write-Warning "Wheel not in SDK directory: $name"
    }
}

$downloadRequirements = Join-Path $project "requirements-download.txt"
if (Test-Path $downloadRequirements) {
    Write-Host "Installing model download dependencies: $downloadRequirements"
    & $python -m pip install -r $downloadRequirements
}

Write-Host "Python environment ready: $python"
if ($missing.Count -gt 0) {
    Write-Warning ("Skipped missing wheels: " + ($missing -join ", "))
}
