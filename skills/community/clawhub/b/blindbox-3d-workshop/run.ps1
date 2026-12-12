<#
.SYNOPSIS
    blindbox-3d-workshop entry point (Agent host calling contract).
.DESCRIPTION
    Agent hosts (WorkBuddy / Qoder / TRAE Work) call the local blindbox service through this script:
    1. Create/reuse a venv and install dependencies on first run;
    2. Probe the named-pipe service, start server.py in the background if not running;
    3. Forward the command and return JSON on stdout.
    NOTE: keep this file ASCII-only. Windows PowerShell 5.1 parses BOM-less .ps1
    files with the system ANSI codepage; non-ASCII characters break the parser.
.EXAMPLE
    .\run.ps1 -Command status
    .\run.ps1 -Command open -Theme cyberpunk
    .\run.ps1 -Command open -Theme custom:dinosaur -Rarity SSR
    .\run.ps1 -Command open -Theme pet -Sketch "D:\paint\cat.png"
    .\run.ps1 -Command open -Theme pet -Preview
    .\run.ps1 -Command setup
#>
param(
    [string]$Command = "status",
    [string]$Theme = "pet",
    [string]$Rarity = "",
    [string]$Seed = "",
    [string]$Sketch = "",
    [string]$ModelsDir = "",
    [switch]$Preview
)

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$Root = $PSScriptRoot
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$ServerLog = Join-Path $Root "server.log"

function Ensure-Venv {
    if (-not (Test-Path $VenvPython)) {
        Write-Host "[run.ps1] First run: creating venv and installing dependencies (may take a few minutes)..."
        python -m venv (Join-Path $Root ".venv")
        & $VenvPython -m pip install -r (Join-Path $Root "requirements.txt") -q --disable-pip-version-check
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[run.ps1] Default index failed, retrying with tuna mirror..."
            & $VenvPython -m pip install -r (Join-Path $Root "requirements.txt") -q --disable-pip-version-check -i https://pypi.tuna.tsinghua.edu.cn/simple
            if ($LASTEXITCODE -ne 0) { throw "Dependency install failed. Check network or set PIP_INDEX_URL." }
        }
    }
}

function Test-ServerAlive {
    & $VenvPython (Join-Path $Root "client.py") status 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

function Start-Server {
    Write-Host "[run.ps1] Starting local model service (named pipe)..."
    if ($ModelsDir -ne "") { $env:BLINDBOX_MODELS_DIR = $ModelsDir }
    $p = Start-Process -FilePath $VenvPython -ArgumentList "`"$(Join-Path $Root 'server.py')`"" `
        -WindowStyle Hidden -RedirectStandardOutput $ServerLog -RedirectStandardError (Join-Path $Root "server.err.log") -PassThru
    # 模型全部懒加载，管道秒级就绪
    $deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $deadline) {
        if (Test-ServerAlive) { return }
        Start-Sleep -Milliseconds 800
    }
    throw "server start timeout, check $ServerLog"
}

Ensure-Venv
if (-not (Test-ServerAlive)) { Start-Server }

switch ($Command.ToLower()) {
    "status" {
        & $VenvPython (Join-Path $Root "client.py") status
    }
    "setup" {
        & $VenvPython (Join-Path $Root "setup_models.py")
    }
    "open" {
        $extra = @($Theme)
        if ($Rarity -ne "") { $extra += "--rarity=$Rarity" }
        if ($Seed -ne "") { $extra += "--seed=$Seed" }
        if ($Sketch -ne "") { $extra += "--sketch=$Sketch" }
        if ($Preview) { $extra += "--preview" }
        & $VenvPython (Join-Path $Root "client.py") open @extra
    }
    "collection" {
        & $VenvPython (Join-Path $Root "client.py") collection
    }
    "shutdown" {
        & $VenvPython -c "import sys; sys.path.insert(0, r'$Root'); from client import call; print(call({'action':'shutdown'}))"
    }
    default {
        throw "Unknown command: $Command (supported: status / setup / open / collection / shutdown)"
    }
}
