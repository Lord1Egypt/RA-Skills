# wo-SAS-discover.ps1 — PowerShell wrapper around the shared SAS discovery engine.
# Dot-source this file, then call Find-SasInstall.
# Read-only: the underlying engine never executes the SAS binary.
#
#   . (Join-Path $PSScriptRoot "wo-SAS-discover.ps1")
#   $info = Find-SasInstall -ConfigPath "C:\path\config.json" -ExplicitPath ""
#   if ($info.Found) { $info.Best.Path; $info.Best.Version }
#
# Returns a PSCustomObject: Found (bool), Installations (array), Best (object|null),
# EngineAvailable (bool). If Python is unavailable, Found=$false and callers should
# fall back to their legacy direct logic.

function Test-SasPythonUsable {
    param([string]$Exe, [string[]]$PrefixArgs = @())
    # Windows Store stubs (WindowsApps\python*.exe) launch the Store and fail;
    # verify the interpreter can actually run code before selecting it.
    if ($Exe -match 'WindowsApps' -and $Exe -match '\\python(3)?\.exe$') { return $false }
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Exe
    $parts = @()
    foreach ($a in $PrefixArgs) { $parts += $a }
    # Use chr() codes to avoid nested quote escaping in the Arguments string.
    $parts += @('-c', '"import sys; sys.stdout.write(chr(80)+chr(89)+chr(79)+chr(75))"')
    $psi.Arguments = ($parts -join ' ')
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.UseShellExecute = $false
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    try {
        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $psi
        if (-not $p.Start()) { return $false }
        $out = $p.StandardOutput.ReadToEnd()
        $p.StandardError.ReadToEnd() | Out-Null
        $p.WaitForExit()
        $code = $p.ExitCode
        $p.Dispose()
        return ($out -match 'PYOK' -and $code -eq 0)
    } catch { return $false }
}

function Find-SasPython {
    # Concrete interpreters first (SOUL.md policy: avoid Windows Store stubs).
    $concrete = @("C:\Tools\Anaconda3\python.exe", "python")
    foreach ($candidate in $concrete) {
        if ($candidate -match '\\') {
            if (-not (Test-Path $candidate)) { continue }
            if (Test-SasPythonUsable -Exe $candidate) { return @{ Exe = $candidate; PrefixArgs = @() } }
        } else {
            $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
            if ($cmd -and (Test-SasPythonUsable -Exe $cmd.Source)) {
                return @{ Exe = $cmd.Source; PrefixArgs = @() }
            }
        }
    }
    foreach ($candidate in @("python3", "py -3")) {
        $parts = @()
        if ($candidate -match ' ') { $parts = $candidate -split ' ' }
        $cmd = Get-Command $parts[0] -ErrorAction SilentlyContinue
        if ($cmd) {
            $prefix = @()
            if ($parts.Count -gt 1) { $prefix = @($parts[1..($parts.Count - 1)]) }
            if (Test-SasPythonUsable -Exe $cmd.Source -PrefixArgs $prefix) {
                return @{ Exe = $cmd.Source; PrefixArgs = $prefix }
            }
        }
    }
    return $null
}

function Find-SasInstall {
    param(
        [string]$ConfigPath = "",
        [string]$ExplicitPath = ""
    )

    $engine = Join-Path $PSScriptRoot "_sas_discover.py"
    $py = Find-SasPython
    $empty = [PSCustomObject]@{
        Found = $false
        Installations = @()
        Best = $null
        EngineAvailable = ($null -ne $py -and (Test-Path $engine))
    }
    if ($null -eq $py -or -not (Test-Path $engine)) { return $empty }

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $py.Exe
    # PowerShell 5.1 / .NET Framework has no ProcessStartInfo.ArgumentList;
    # build a quoted Arguments string instead.
    $parts = @()
    foreach ($a in $py.PrefixArgs) { $parts += $a }
    $parts += ('"' + $engine + '"')
    $parts += @("--format", "json")
    if ($ConfigPath) { $parts += @("--config", ('"' + $ConfigPath + '"')) }
    if ($ExplicitPath) { $parts += @("--explicit", ('"' + $ExplicitPath + '"')) }
    $psi.Arguments = ($parts -join ' ')
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.UseShellExecute = $false
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden

    try {
        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $psi
        if (-not $p.Start()) { return $empty }
        $stdout = $p.StandardOutput.ReadToEnd()
        $stderr = $p.StandardError.ReadToEnd()
        $p.WaitForExit()
        $p.Dispose()
        if (-not $stdout -or $stdout.Trim().Length -eq 0) {
            if ($stderr -and $stderr.Trim().Length -gt 0) {
                Write-Warning "SAS discovery engine error: $($stderr.Trim())"
            }
            return $empty
        }

        $data = $stdout | ConvertFrom-Json
        return [PSCustomObject]@{
            Found = [bool]$data.found
            Installations = @($data.installations)
            Best = $data.best
            EngineAvailable = $true
        }
    } catch {
        return $empty
    }
}
