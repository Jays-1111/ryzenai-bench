param(
    [string]$SdkVersion = "1.8.0"
)

$ErrorActionPreference = "Stop"
$project = Split-Path $PSScriptRoot -Parent
$requirements = Join-Path $project "requirements-download.txt"
if (-not (Test-Path $requirements)) {
    throw "Missing requirements file: $requirements"
}

function Resolve-BenchPython {
    param(
        [string]$ProjectRoot,
        [string]$SdkVersion
    )
    $envNames = @("ryzen-ai-$SdkVersion", "ryzen-ai-1.9.0", "ryzen-ai-1.8.0", "ryzen-ai-1.7.1") | Select-Object -Unique
    $dotVenv = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    if (Test-Path $dotVenv) {
        return $dotVenv
    }
    foreach ($envName in $envNames) {
        $venvPython = Join-Path $ProjectRoot "python_env\$envName\Scripts\python.exe"
        if (Test-Path $venvPython) {
            return $venvPython
        }
    }
    if ($env:CONDA_EXE) {
        $condaRoot = Split-Path (Split-Path $env:CONDA_EXE -Parent) -Parent
    } else {
        $condaRoot = Join-Path $env:USERPROFILE "miniconda3"
    }
    foreach ($envName in $envNames) {
        $condaPython = Join-Path $condaRoot "envs\$envName\python.exe"
        if (Test-Path $condaPython) {
            return $condaPython
        }
    }
    return $null
}

$python = Resolve-BenchPython -ProjectRoot $project -SdkVersion $SdkVersion
if (-not $python) {
    $envDir = Join-Path $project "python_env\ryzen-ai-$SdkVersion"
    $python = Join-Path $envDir "Scripts\python.exe"
    Write-Host "Creating Python 3.12 environment: $envDir"
    $creator = $null
    foreach ($candidate in @(
        (Join-Path $env:USERPROFILE "miniconda3\envs\ryzen-ai-$SdkVersion\python.exe"),
        (Join-Path $env:USERPROFILE "miniconda3\python.exe")
    )) {
        if (Test-Path $candidate) {
            $creator = $candidate
            break
        }
    }
    if ($creator) {
        & $creator -m venv $envDir
    } else {
        py -3.12 -m venv $envDir
    }
    if (-not (Test-Path $python)) {
        throw "Python 3.12 venv was not created. Install Python 3.12 and try again: $python"
    }
}

Write-Host "Using $python"
Write-Host "Installing $requirements"
& $python -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "pip install failed with $LASTEXITCODE"
}
Write-Host "Download dependencies ready."
Write-Host "Start the dashboard with: .\scripts\run_dashboard.ps1"
