$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
function Invoke-CheckedCommand {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed with exit code $LASTEXITCODE" }
}
Invoke-CheckedCommand python @("-m", "ruff", "check", ".")
Invoke-CheckedCommand python @("-m", "pytest")
Invoke-CheckedCommand python @("-m", "mypy")
Invoke-CheckedCommand npm.cmd @("--prefix", "frontend", "run", "lint")
Invoke-CheckedCommand npm.cmd @("--prefix", "frontend", "run", "test")
Invoke-CheckedCommand npm.cmd @("--prefix", "frontend", "run", "build")