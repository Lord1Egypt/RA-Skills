$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$workspaceRoot = Split-Path -Parent $projectRoot
$qoderScript = Join-Path $workspaceRoot "qoder-local.ps1"
$transcriptPath = Join-Path $projectRoot "docs\assets\qoder-agent-run.txt"
$promptText = "You must use the enabled local-doc-guardian Skill. Inspect examples\sample-sensitive.pdf for external sharing, generate a risk report and a redacted copy, and never modify the source file. Summarize only the risk level, finding count, report path, redacted-copy path, and local processing time."

$Host.UI.RawUI.WindowTitle = "Qoder CLI | Local Doc Guardian Agent Run"
Clear-Host
Write-Host "Qoder CLI 1.1.9 | Real Agent Skill Run" -ForegroundColor Cyan
Write-Host "Project: Local Doc Guardian"
Write-Host "Working directory: $projectRoot"
Write-Host ""
Write-Host "User request:" -ForegroundColor Yellow
Write-Host $promptText
Write-Host ""
Write-Host "Qoder result:" -ForegroundColor Green

& $qoderScript -p -w $projectRoot --permission-mode auto --max-output-tokens 1600 --output-format text --name "local-doc-guardian-evidence" $promptText 2>&1 |
    Tee-Object -FilePath $transcriptPath

if ($LASTEXITCODE -ne 0) {
    throw "Qoder CLI failed with exit code $LASTEXITCODE"
}

"QODER_EVIDENCE_COMPLETE" | Add-Content -LiteralPath $transcriptPath -Encoding utf8
Write-Host ""
Write-Host "QODER_EVIDENCE_COMPLETE" -ForegroundColor Cyan
Write-Host "This window will close automatically in 50 seconds."
Start-Sleep -Seconds 50
