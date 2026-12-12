param(
    [string]$Command = 'status',
    [string]$Query = '',
    [switch]$Execute,
    [string]$Partition = '',
    [int]$Port = 8765,
    [switch]$Json,
    [switch]$Watch
)

$ErrorActionPreference = 'Stop'

# Project root directory
$SkillDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Python interpreter path (auto-detect)
$PythonExe = $null

# Try candidates in order
$pythonCandidates = @('python', 'python3', 'py')
foreach ($cmd in $pythonCandidates) {
    $found = (Get-Command $cmd -ErrorAction SilentlyContinue).Source
    if ($found) {
        try {
            $version = & $found --version 2>$null
            if ($LASTEXITCODE -eq 0 -and $version -match 'Python 3') {
                $PythonExe = $found
                break
            }
        } catch {
            continue
        }
    }
}

# Fallback: check common install locations
if (-not $PythonExe) {
    $commonPaths = @(
        "$env:USERPROFILE\miniconda3\python.exe",
        "$env:USERPROFILE\anaconda3\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe",
        'C:\Python39\python.exe',
        'C:\Python310\python.exe',
        'C:\Python311\python.exe',
        'C:\Python312\python.exe',
        'C:\Python313\python.exe'
    )
    foreach ($p in $commonPaths) {
        $resolved = Resolve-Path $p -ErrorAction SilentlyContinue
        if ($resolved) {
            $PythonExe = $resolved.Path
            break
        }
    }
}

if (-not $PythonExe) {
    Write-Host "[Error] Python 3.9+ not found. Please install Python and add it to PATH." -ForegroundColor Red
    exit 1
}

# HTTP Server mode
if ($Command -eq 'server') {
    Write-Host "[FileGovernor] Starting HTTP Server on port $Port..." -ForegroundColor Cyan
    & $PythonExe "$SkillDir\src\server.py" "--port" "$Port"
    exit $LASTEXITCODE
}

# Build command arguments
$CmdArgs = @("$SkillDir\src\main.py", $Command)

if ($Command -eq 'search' -and $Query -ne '') {
    $CmdArgs += $Query
}

if ($Execute) {
    $CmdArgs += '--execute'
}

if ($Partition -ne '') {
    $CmdArgs += '--partition'
    $CmdArgs += $Partition
}

if ($Json) {
    $CmdArgs += '--json'
}

if ($Watch) {
    $CmdArgs += '--watch'
}

# Execute command
Set-Location $SkillDir
& $PythonExe $CmdArgs
exit $LASTEXITCODE
