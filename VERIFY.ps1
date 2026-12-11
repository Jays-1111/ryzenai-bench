param(
    [string]$SdkVersion = "1.9.0",
    [string]$SdkDir = "",
    [string]$ModelDir = "",
    [switch]$SkipTests,
    [switch]$Benchmark
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$arguments = @(
    "scripts\verify_machine.py",
    "--sdk-version", $SdkVersion
)
if ($SdkDir) {
    $arguments += @("--sdk-dir", $SdkDir)
}
if ($ModelDir) {
    $arguments += @("--model-dir", $ModelDir)
}
if ($SkipTests) {
    $arguments += "--skip-tests"
}
if ($Benchmark) {
    $arguments += "--benchmark"
}

python @arguments
exit $LASTEXITCODE
