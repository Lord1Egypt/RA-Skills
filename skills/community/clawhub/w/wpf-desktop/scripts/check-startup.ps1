#Requires -Version 7.4
[CmdletBinding(DefaultParameterSetName='Report')]
param(
    [Parameter(Mandatory,ParameterSetName='Report')][string]$Report,
    [Parameter(Mandatory,ParameterSetName='Live')][string]$Executable,
    [Parameter(Mandatory,ParameterSetName='Live')][string]$AppId,
    [Parameter(Mandatory,ParameterSetName='Live')][ValidateSet('plain','off','admin')][string]$Mode,
    [Parameter(ParameterSetName='Live')][string]$TrayArguments = '--tray',
    [Parameter(ParameterSetName='Live')][string]$PlainArguments,
    [Parameter(ParameterSetName='Live')][string]$LegacyRunValueName,
    [Parameter(ParameterSetName='Live')][int]$LogonDelaySeconds = 3,
    [Parameter(ParameterSetName='Live')][switch]$UseStartupShortcut
)

$ErrorActionPreference = 'Stop'
$live = $PSCmdlet.ParameterSetName -eq 'Live'
if ($live) {
    $exe = Get-Item -LiteralPath $Executable
    $options = @{
        AppId=$AppId; ExecutableName=$exe.Name; TrayArguments=$TrayArguments
        LogonDelaySeconds=$LogonDelaySeconds; UseStartupShortcut=$UseStartupShortcut.IsPresent
    }
    foreach ($key in 'PlainArguments','LegacyRunValueName') {
        if ($PSBoundParameters.ContainsKey($key)) { $options[$key] = $PSBoundParameters[$key] }
    }
} else { $source = (Resolve-Path -LiteralPath $Report).Path }
$templates = Join-Path $PSScriptRoot '../templates'
$root = [IO.Directory]::CreateTempSubdirectory('wpf-startup-audit-')
try {
    if ($live) {
        $source = Join-Path $root.FullName 'options.json'
        $options | ConvertTo-Json | Set-Content -LiteralPath $source -Encoding utf8NoBOM
        $inputs = @('--live',$source,$exe.FullName,$Mode.ToLowerInvariant())
    } else { $inputs = @($source) }
    # This temporary compilation sits outside the caller's global.json scope.
    Copy-Item -LiteralPath (Join-Path $templates 'global.json') -Destination $root.FullName
    $project = New-Item -ItemType Directory -Path (Join-Path $root.FullName 'audit')
    Copy-Item -LiteralPath (Join-Path $templates 'ElevatedStartup.cs') -Destination $root.FullName
    Copy-Item -LiteralPath (Join-Path $templates 'ElevatedStartup.Tests/ElevatedStartup.Tests.csproj.txt') -Destination (Join-Path $project.FullName 'Audit.csproj')
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'StartupReadback.cs') -Destination (Join-Path $project.FullName 'Program.cs')
    Push-Location $project.FullName
    try {
        dotnet run -c Release -- @inputs
        if ($LASTEXITCODE) { throw 'Startup readback failed' }
    } finally { Pop-Location }
} finally {
    if ($root.Parent.FullName -eq [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetTempPath()) -and
        $root.Name.StartsWith('wpf-startup-audit-')) {
        Remove-Item -LiteralPath $root.FullName -Recurse -Force
    }
}
