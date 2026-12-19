# Compile a Connect IQ watch-face project into a .prg for Garmin FR235.
# All paths are parameters so the skill works in any workspace.
#
# Usage (PowerShell):
#   .\compile_prg.ps1 -Root <ciq-workdir> -Project <project-dir> `
#       -Output <out.prg> -Device fr235
#
# Prerequisites under -Root (see references/toolchain.md):
#   jre\jdk-*\bin\java.exe        a JRE 17
#   sdk\bin\monkeybrains.jar      Connect IQ SDK compiler
#   home\Roaming\Garmin\ConnectIQ\Devices\fr235\   extracted device definition
#   developer_key.der             signing key (gen_key.py)

param(
    [Parameter(Mandatory=$true)] [string] $Root,
    [Parameter(Mandatory=$true)] [string] $Project,
    [string] $Output   = "",
    [string] $Device   = "fr235",
    [string] $KeyFile  = "",
    [string] $LogFile  = ""
)

$ErrorActionPreference = 'Continue'
$Root     = (Resolve-Path $Root).Path
$Project  = (Resolve-Path $Project).Path
if (-not $Output)  { $Output  = Join-Path $Root "$Device.prg" }
if (-not $KeyFile) { $KeyFile = Join-Path $Root 'developer_key.der' }
if (-not $LogFile) { $LogFile = Join-Path $Root 'compile_log.txt' }

$lines = @()

# The compiler reads device JSON from %APPDATA%\Garmin\ConnectIQ\Devices and
# writes caches under user.home. Redirect both into $Root so no global state is touched.
$appdata = Join-Path $Root 'home\Roaming'
$env:APPDATA    = $appdata
$env:USERPROFILE = (Join-Path $Root 'home')

$java = (Get-ChildItem (Join-Path $Root 'jre') -Recurse -Filter java.exe |
         Where-Object { $_.FullName -match 'bin\\java.exe$' } | Select-Object -First 1).FullName
$cp   = Join-Path $Root 'sdk\bin\monkeybrains.jar'
$jungle = Join-Path $Project 'monkey.jungle'

$lines += "java: $java"
$lines += "cp:   $cp"
$lines += "dev:  $Device"

Remove-Item $Output -Force -ErrorAction SilentlyContinue
$jargs = @("-Duser.home=$Root\home",
           '-cp', $cp, 'com.garmin.monkeybrains.Monkeybrains',
           '-d', $Device, '-f', $jungle, '-o', $Output,
           '-y', $KeyFile, '-w')
$res = & $java @jargs 2>&1
$lines += $res | Select-Object -First 60
$lines += "EXIT: $LASTEXITCODE"
$lines += "PRG exists: $(Test-Path $Output)"
if (Test-Path $Output) {
    $lines += "PRG size: $((Get-Item $Output).Length) bytes"
    $lines += "PRG sha256: $((Get-FileHash $Output -Algorithm SHA256).Hash.ToLower())"
}
$lines | Out-File $LogFile -Encoding UTF8
$lines | ForEach-Object { Write-Output $_ }
