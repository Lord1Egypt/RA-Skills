#!/usr/bin/env pwsh
<#
.SYNOPSIS
  t3-pair - mint a T3 Code pairing link on one machine and open it in another machine's T3 Code desktop app.

.DESCRIPTION
  A pairing link is a password, so it is never printed: it exists only inside this process and in the open
  command sent to the viewer. The viewer's app then asks "Add the backend at <origin>?", and only the user
  clicks Add. Nothing is written to disk. Exit codes: 0 opened, 2 bad arguments or minting failed, 3 the link
  could not be opened. -DryRun touches nothing and exits 0.

.EXAMPLE
  t3-pair.ps1 -MintOn local -Origin https://<machine>.<tailnet>.ts.net:8443 -OpenOn mac-air -ViewerOs macos
  t3-pair.ps1 -MintOn mac-air -Origin https://<machine>.<tailnet>.ts.net -OpenOn local
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$MintOn,
    [Parameter(Mandatory = $true)][string]$Origin,
    [Parameter(Mandatory = $true)][string]$OpenOn,
    [ValidateSet('macos', 'linux', 'windows')][string]$ViewerOs,
    [string]$Label,
    [ValidatePattern('^\d+[smh]$')][string]$Ttl = '15m',
    [string]$T3Cmd = 't3',
    [string]$SshCmd = 'ssh',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$SshOptions = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10')
$LinuxSession = @'
XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"; export XDG_RUNTIME_DIR
s="$(systemctl --user show-environment 2>/dev/null)"
[ -z "$DISPLAY" ] && DISPLAY="$(printf '%s\n' "$s" | sed -n 's/^DISPLAY=//p')"
[ -z "$XAUTHORITY" ] && XAUTHORITY="$(printf '%s\n' "$s" | sed -n 's/^XAUTHORITY=//p')"
[ -z "$DBUS_SESSION_BUS_ADDRESS" ] && DBUS_SESSION_BUS_ADDRESS="$(printf '%s\n' "$s" | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')"
export DISPLAY="${DISPLAY:-:0}" DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
[ -n "$XAUTHORITY" ] && export XAUTHORITY
'@

function Stop-With([int]$Code, [string]$Message) {
    [Console]::Error.WriteLine("t3-pair: $Message")
    exit $Code
}

function Get-AppLink([string]$Token) {
    't3code://pair?pairingUrl=' + [uri]::EscapeDataString("$Origin/pair#token=$Token")
}

foreach ($pair in @(@('MintOn', $MintOn), @('OpenOn', $OpenOn))) {
    if ($pair[1] -ne 'local' -and $pair[1] -match '\s') {
        Stop-With 2 "-$($pair[0]) must be 'local' or one SSH host alias without spaces."
    }
}
if ($Origin -notmatch '^https?://[A-Za-z0-9.-]+(:\d+)?$') {
    Stop-With 2 '-Origin must be a bare origin the viewer can reach, such as https://<machine>.<tailnet>.ts.net, with no path.'
}

$Here = if ($IsMacOS) { 'macos' } elseif ($IsLinux) { 'linux' } else { 'windows' }
if ($OpenOn -eq 'local') {
    if (-not $ViewerOs) { $ViewerOs = $Here }
    elseif ($ViewerOs -ne $Here) { Stop-With 2 "-OpenOn local opens the link on this machine, which is $Here, not $ViewerOs." }
}
elseif (-not $ViewerOs) { Stop-With 2 '-ViewerOs is required when -OpenOn is an SSH alias.' }
elseif ($ViewerOs -eq 'windows') {
    Stop-With 2 'Opening a link on a remote Windows machine is not supported. Run this script there with -OpenOn local.'
}

if (-not $Label) { $Label = if ($OpenOn -eq 'local') { 'app' } else { "$OpenOn app" } }
if ($Label -match '[''"`]') { Stop-With 2 '-Label cannot contain quotes.' }

if ($DryRun) {
    Write-Output 'dry run: nothing minted, nothing opened'
    Write-Output ('link:    ' + (Get-AppLink '<hidden>'))
    exit 0
}

try {
    if ($MintOn -eq 'local') {
        $minted = (& $T3Cmd pair --label $Label --ttl $Ttl 2>&1 | Out-String)
    } else {
        $minted = (& $SshCmd @SshOptions $MintOn "~/.t3/bin/t3 pair --label '$Label' --ttl $Ttl 2>&1" 2>&1 | Out-String)
    }
} catch {
    Stop-With 2 "minting on $MintOn failed to start: $($_.Exception.Message)"
}
$token = [regex]::Match($minted, 'token=([A-Za-z0-9]+)')
if (-not $token.Success) {
    $shown = $minted -split '\r?\n' | Where-Object { $_.Trim() -and $_ -notmatch '[\u2580-\u259F]' } |
        ForEach-Object { $_ -replace 'token=\S+', 'token=<hidden>' } | Select-Object -Last 2
    Stop-With 2 "minting on $MintOn printed no pairing token: $($shown -join ' | ')"
}
$expires = [regex]::Match($minted, '(?m)^\s*Expires:\s*(\S+)')
$expires = if ($expires.Success) { $expires.Groups[1].Value } else { 'unknown' }

$appLink = Get-AppLink $token.Groups[1].Value
if ($OpenOn -eq 'local') {
    try {
        switch ($ViewerOs) {
            'macos' { & open $appLink; $opened = $LASTEXITCODE }
            'linux' { & env -u ELECTRON_RUN_AS_NODE xdg-open $appLink; $opened = $LASTEXITCODE }
            'windows' { Start-Process -FilePath $appLink -ErrorAction Stop; $opened = 0 }
        }
    } catch {
        [Console]::Error.WriteLine("t3-pair: opening the link on this machine failed: $($_.Exception.Message)")
        $opened = 3
    }
} else {
    $quoted = "'" + $appLink + "'"
    $command = switch ($ViewerOs) {
        'macos' { 'open ' + $quoted + '; echo "OPEN_EXIT=$?"' }
        'linux' { $LinuxSession.Trim() + "`n" + 'env -u ELECTRON_RUN_AS_NODE xdg-open ' + $quoted + '; echo "OPEN_EXIT=$?"' }
    }
    $shown = (& $SshCmd @SshOptions $OpenOn $command 2>&1 | Out-String)
    $code = [regex]::Match($shown, 'OPEN_EXIT=(\d+)')
    if ($code.Success) { $opened = [int]$code.Groups[1].Value }
    else {
        $opened = 3
        [Console]::Error.WriteLine('t3-pair: could not reach the viewer: ' + (($shown -split '\r?\n' | Where-Object { $_.Trim() }) -join ' | '))
    }
}

Write-Output "minted:  $Label on $MintOn, link expires $expires"
Write-Output "opened:  on $OpenOn ($ViewerOs), exit $opened"
Write-Output "next:    the app on $OpenOn asks `"Add the backend at ${Origin}?`" - only the user clicks Add, before $expires"
Write-Output 'verify:  on the minted machine, t3 auth session list must show a desktop or mobile client from the viewer'
if ($opened -ne 0) { exit 3 }
exit 0
