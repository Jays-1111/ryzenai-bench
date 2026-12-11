param(
    [string]$ProjectRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$OutputRoot = "outputs\real",
    [int]$Port = 8765,
    [switch]$NoOpen
)

$ErrorActionPreference = "Stop"

function Resolve-BenchPython {
    param([string]$ProjectRoot)
    $envNames = @("ryzen-ai-1.9.0", "ryzen-ai-1.8.0", "ryzen-ai-1.7.1")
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

$python = Resolve-BenchPython -ProjectRoot $ProjectRoot
if (-not $python) {
    $python = "python"
}

Push-Location $ProjectRoot
try {
    Write-Host "下载/测试全过程会实时显示在本窗口（runner 输出也会直接打印）。"
    Write-Host "请保持本 PowerShell 打开；日志同时备份到 outputs\logs\dashboard-flow.log。"
    $argsList = @(
        "-m", "rai_bench.dashboard_server",
        "--project-root", ".",
        "--output-root", $OutputRoot,
        "--port", "$Port"
    )
    if ($NoOpen) {
        $argsList += "--no-open"
    }
    & $python @argsList
} finally {
    Pop-Location
}
