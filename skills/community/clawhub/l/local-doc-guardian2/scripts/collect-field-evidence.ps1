param(
    [string]$OutputDir = (Join-Path $PSScriptRoot "..\.runtime\field-evidence"),
    [int]$Runs = 3
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

& (Join-Path $PSScriptRoot "run.ps1") --devices --format json | Set-Content -Encoding UTF8 (Join-Path $OutputDir "devices.json")
& (Join-Path $PSScriptRoot "benchmark.ps1") -InputFile (Join-Path $root "examples\sample-sensitive.png") -Runs $Runs -Device AUTO -Json | Set-Content -Encoding UTF8 (Join-Path $OutputDir "benchmark-image.json")
& (Join-Path $PSScriptRoot "benchmark.ps1") -InputFile (Join-Path $root "examples\sample-sensitive.pdf") -Runs $Runs -Device AUTO -Json | Set-Content -Encoding UTF8 (Join-Path $OutputDir "benchmark-pdf.json")

[ordered]@{
    captured_at = (Get-Date).ToString("o")
    machine = $env:COMPUTERNAME
    device_probe = (Join-Path $OutputDir "devices.json")
    image_benchmark = (Join-Path $OutputDir "benchmark-image.json")
    pdf_benchmark = (Join-Path $OutputDir "benchmark-pdf.json")
    note = "现场应在 Intel Core Ultra 设备运行，并把整个目录作为路演证据附件。"
} | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $OutputDir "MANIFEST.json")

Write-Output "现场证据已写入: $OutputDir"
