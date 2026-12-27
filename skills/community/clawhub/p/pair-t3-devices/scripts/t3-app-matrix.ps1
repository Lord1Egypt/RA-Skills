#!/usr/bin/env pwsh
<#
.SYNOPSIS
  t3-app-matrix - which T3 Code app is connected to which of your machines.

.DESCRIPTION
  Runs `t3 auth session list` on this machine and on each machine you can reach over SSH, then prints one row
  per app and one column per machine. `app: <client>` means that app is signed in there and lists that
  machine's sessions; `agent-link` means only agents can work there. Read-only, nothing is written. A machine whose
  alias cannot be reached gets a `?` column. Exit codes: 0 printed, 2 bad arguments, 1 printed but a machine could
  not be reached.

.EXAMPLE
  t3-app-matrix.ps1 -Remote 'laptop=mac-air', 'box=linux-box' -LocalName pc -Names '203.0.113.10=phone'
#>
[CmdletBinding()]
param(
    [string[]]$Remote = @(),
    [string[]]$Names = @(),
    [string]$LocalName = 'this device',
    [string]$T3Cmd = 't3',
    [string]$SshCmd = 'ssh',
    [string]$TailscaleCmd = 'tailscale'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$SshOptions = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10')
$OwnAddressesCommand = 'tailscale ip 2>/dev/null || /Applications/Tailscale.app/Contents/MacOS/Tailscale ip 2>/dev/null; hostname -I 2>/dev/null'

function Stop-With([int]$Code, [string]$Message) {
    [Console]::Error.WriteLine("t3-app-matrix: $Message")
    exit $Code
}

function Split-Entry([string]$Entry, [string]$Shape) {
    $split = $Entry.IndexOf('=')
    if ($split -lt 1 -or $split -eq $Entry.Length - 1) { Stop-With 2 "$Shape (got '$Entry')." }
    return @($Entry.Substring(0, $split), $Entry.Substring($split + 1))
}

$AddressNames = @{}
foreach ($entry in $Names) { $parts = Split-Entry $entry '-Names entries look like address=label'; $AddressNames[$parts[0]] = $parts[1] }

$Hosts = [ordered]@{ local = $LocalName }
foreach ($entry in $Remote) { $parts = Split-Entry $entry '-Remote entries look like name=ssh-alias'; $Hosts[$parts[1]] = $parts[0] }

$Own = @{}
try {
    $status = (& $TailscaleCmd status --json 2>$null | Out-String)
    if ($status.Trim()) {
        $tailnet = $status | ConvertFrom-Json
        $Own[$LocalName] = @($tailnet.Self.TailscaleIPs)
        foreach ($ip in $tailnet.Self.TailscaleIPs) { $AddressNames[$ip] = $LocalName }
        foreach ($peer in $tailnet.Peer.PSObject.Properties.Value) {
            if (-not $peer.DNSName) { continue }
            foreach ($ip in $peer.TailscaleIPs) {
                if (-not $AddressNames.ContainsKey($ip)) { $AddressNames[$ip] = ($peer.DNSName -split '\.')[0] }
            }
        }
    }
} catch { }

function ConvertTo-Sessions([string]$Text) {
    foreach ($block in ($Text -split '(\r?\n\s*){2,}')) {
        $client = [regex]::Match($block, '(?m)^\s*client:\s*(.+?)\s*$')
        if (-not $client.Success) { continue }
        $fields = $client.Groups[1].Value -split '\s+\|\s+'
        [pscustomobject]@{ Name = $fields[0]; Kind = $fields[1]; Address = $fields[-1] }
    }
}

try {
    foreach ($alias in $Hosts.Keys) {
        if ($alias -eq 'local') { continue }
        $shown = (& $SshCmd @SshOptions $alias $OwnAddressesCommand 2>$null | Out-String)
        $Own[$Hosts[$alias]] = @($shown -split '\s+' | Where-Object { $_ -match '^[0-9a-f:.]+$' })
        foreach ($ip in $Own[$Hosts[$alias]]) { $AddressNames[$ip] = $Hosts[$alias] }
    }
} catch { Stop-With 2 "could not run ssh: $($_.Exception.Message)" }

$Apps = @{}
$Links = @{}
$Unreached = @()
$Viewers = [System.Collections.Generic.List[string]]::new()
function Add-Viewer([string]$Name) { if ($Name -and -not $Viewers.Contains($Name)) { $Viewers.Add($Name) } }
foreach ($name in $Hosts.Values) { Add-Viewer $name }

foreach ($alias in $Hosts.Keys) {
    $hostName = $Hosts[$alias]
    try {
        $text = if ($alias -eq 'local') { (& $T3Cmd auth session list 2>&1 | Out-String) }
                else { (& $SshCmd @SshOptions $alias "~/.t3/bin/t3 auth session list 2>&1" 2>&1 | Out-String) }
    } catch {
        if ($alias -eq 'local') { Stop-With 2 "could not run t3 here: $($_.Exception.Message)" }
        $Unreached += $hostName
        continue
    }
    $sessions = @(ConvertTo-Sessions $text)
    if ($alias -ne 'local' -and $sessions.Count -eq 0) { $Unreached += $hostName; continue }

    $ownAddresses = @('127.0.0.1') + @($Own[$hostName])

    foreach ($session in $sessions) {
        if ($ownAddresses -contains $session.Address) { $viewer = $hostName }
        elseif ($AddressNames.ContainsKey($session.Address)) { $viewer = $AddressNames[$session.Address] }
        else { $viewer = $session.Address }
        Add-Viewer $viewer
        $key = "$viewer|$hostName"
        if ($session.Kind -eq 'bot') { $Links[$key] = $true }
        elseif ($session.Kind -in @('desktop', 'mobile')) {
            if (-not $Apps[$key]) { $Apps[$key] = [System.Collections.Generic.List[string]]::new() }
            if (-not $Apps[$key].Contains($session.Name)) { $Apps[$key].Add($session.Name) }
        }
    }
}

function Get-Cell([string]$Viewer, [string]$HostName) {
    if ($Unreached -contains $HostName) { return '?' }
    if ($Viewer -eq $HostName) { return 'local' }
    $key = "$Viewer|$HostName"
    $parts = @()
    if ($Apps[$key]) { $parts += 'app: ' + ($Apps[$key] -join ', ') }
    if ($Links[$key]) { $parts += 'agent-link' }
    if (-not $parts) { return '-' }
    return $parts -join ' + '
}

$columns = @('app') + @($Hosts.Values)
$rows = @($Viewers | Sort-Object @{ Expression = { if ($_ -eq $LocalName) { '0' } else { '1' } } }, { $_ })
$width = @{}
foreach ($column in $columns) {
    $cells = if ($column -eq 'app') { $rows } else { $rows | ForEach-Object { Get-Cell $_ $column } }
    $width[$column] = (($cells + $column | ForEach-Object { $_.Length } | Measure-Object -Maximum).Maximum)
}

Write-Output 'T3 Code app connections. Rows: the app. Columns: the machine it can see.'
Write-Output 'app: <client> = that app is signed in there and lists its sessions. agent-link = only agents can work there. ? = no SSH route to that machine.'
Write-Output ''
$line = $columns | ForEach-Object { $_.PadRight($width[$_]) }
Write-Output ($line -join '  ')
Write-Output (($columns | ForEach-Object { '-' * $width[$_] }) -join '  ')
foreach ($row in $rows) {
    $line = $columns | ForEach-Object { if ($_ -eq 'app') { $row.PadRight($width[$_]) } else { (Get-Cell $row $_).PadRight($width[$_]) } }
    Write-Output ($line -join '  ')
}
if ($Unreached) {
    Write-Output ''
    Write-Output "not reached: $($Unreached -join ', ') (give it an SSH alias in -Remote, or run 't3 auth session list' there)"
    exit 1
}
exit 0
