$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
sam build
if ($LASTEXITCODE -ne 0) { throw "SAM build failed with exit code $LASTEXITCODE" }