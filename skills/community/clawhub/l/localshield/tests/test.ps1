$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'

$root = Split-Path -Parent $PSScriptRoot
$python = $env:LOCALSHIELD_PYTHON
if ([string]::IsNullOrWhiteSpace($python)) {
    $runtimePython = Join-Path $root '.runtime\venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $runtimePython) { $python = $runtimePython }
    else {
        $candidate = Get-Command python -ErrorAction SilentlyContinue
        if ($candidate) { $python = $candidate.Source }
    }
}
if ([string]::IsNullOrWhiteSpace($python)) { throw 'Python was not found.' }

& $python -m unittest discover -s (Join-Path $root 'tests') -p 'test_*.py' -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python (Join-Path $root 'scripts\train_context_model.py') --check
exit $LASTEXITCODE
