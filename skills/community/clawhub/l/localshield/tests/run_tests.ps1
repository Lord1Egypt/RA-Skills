$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'test.ps1')
exit $LASTEXITCODE
