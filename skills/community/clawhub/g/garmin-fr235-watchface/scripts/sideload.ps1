# Back up the existing apps folder on the watch, then sideload a .prg,
# and verify the copy by SHA256. Read-only with respect to all FIT data.
#
# Usage (PowerShell):
#   .\sideload.ps1 -Source <out.prg> -WatchApps "D:\GARMIN\APPS" `
#       -BackupDir <backup-dir> -FileName RUN235.PRG

param(
    [Parameter(Mandatory=$true)] [string] $Source,
    [string] $WatchApps  = "D:\GARMIN\APPS",
    [Parameter(Mandatory=$true)] [string] $BackupDir,
    [string] $FileName   = "RUN235.PRG",
    [string] $LogFile    = ""
)

$lines = @()
if (-not (Test-Path $WatchApps)) {
    $lines += "WATCH NOT CONNECTED at $WatchApps - abort"
    if ($LogFile) { $lines | Out-File $LogFile -Encoding UTF8 }
    Write-Output ($lines -join "`n"); exit 1
}
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$dst = Join-Path $WatchApps $FileName

# Back up the previous version of the same file with a timestamp.
if (Test-Path $dst) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $bak = Join-Path $BackupDir ($FileName -replace '\.PRG$', "_$stamp.PRG")
    Copy-Item $dst $bak -Force
    $lines += "previous version backed up -> $bak"
}
Copy-Item $Source $dst -Force
$h1 = (Get-FileHash $Source -Algorithm SHA256).Hash
$h2 = (Get-FileHash $dst -Algorithm SHA256).Hash
$lines += "copied: $(Test-Path $dst)"
$lines += "dest size: $((Get-Item $dst).Length)"
$lines += "sha256 match: $($h1 -eq $h2)"
$lines += "src sha: $($h1.ToLower())"
$lines += "dst sha: $($h2.ToLower())"
if ($LogFile) { $lines | Out-File $LogFile -Encoding UTF8 }
$lines | ForEach-Object { Write-Output $_ }

# Rollback: copy <BackupDir>\<name>_<stamp>.PRG back to $dst (or just delete $dst).
