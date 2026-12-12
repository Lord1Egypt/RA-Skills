# invoke_hidden.ps1 — shared headless launcher for statsoft-cli
#
# Purpose
# -------
# Every third-party statistical binary invoked by this skill is launched
# through THIS helper so that NO visible window ever appears (the skill's
# default: never pop a GUI). Detection-only scripts (setup_*.ps1) never run
# binaries, so they are unaffected; this is used only by the execution
# wrappers (statsoft-*.ps1) and by the cross-platform verify steps.
#
# Why the target executable is launched DIRECTLY (not via cmd.exe /c)
# -------------------------------------------------------------------
# An earlier revision built one command line and handed it to `cmd.exe /c`.
# That exposed a command-injection surface: any argument (e.g. a batch data
# filename) containing cmd metacharacters & | ^ < > ( ) ! % or " could be
# re-interpreted by the shell instead of passed through as data. The ClawHub
# security audit flagged exactly this ("Arbitrary command execution through
# unescaped StatTransfer batch filenames").
#
# Launching ProcessStartInfo with FileName = the target executable removes the
# shell entirely — there is no command line to re-parse. Arguments are quoted
# with the standard Windows CommandLineToArgvW rules so the child receives the
# exact argv the caller supplied, metacharacters included. This also avoids
# the Start-Process / Env: provider case-sensitivity crash ("已添加项。字典中的关键字")
# that some host shells trigger with duplicate-cased proxy variables, because
# System.Diagnostics.Process inherits the native environment block directly.
#
# WindowStyle=Hidden only — do NOT set CreateNoWindow. CreateNoWindow strips the
# window station from GUI-subsystem children (Stata is one) and makes them fail
# to start (exit code 1, no output). WindowStyle=Hidden hides the window while
# keeping a valid window station; console children (SAS/StatTransfer) show no
# window either way.
#
# Behaviour
# ---------
#   * Launches the target executable directly with no shell; stdout/stderr are
#     captured via redirected streams and read asynchronously (no pipe deadlock).
#   * -Wait blocks until the process exits; exit code is captured.
#   * stdout/stderr are read back into strings so callers can surface output
#     without showing a window.
#
# This is the single enforcement point for the "no popup" default. Do not bypass
# it by calling `& <exe>` directly from an executor.

function Append-Backslashes {
    param([System.Text.StringBuilder]$Builder, [int]$Count)
    for ($n = 0; $n -lt $Count; $n++) { [void]$Builder.Append('\') }
}

function Quote-StatArg {
    param([string]$Arg)
    # Windows CommandLineToArgvW quoting: wrap args containing whitespace or
    # quotes, escape backslashes before quotes and at the very end.
    if ($Arg -notmatch '[\s"]') { return $Arg }
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.Append('"')
    $i = 0
    while ($i -lt $Arg.Length) {
        $bs = 0
        while ($i -lt $Arg.Length -and $Arg[$i] -eq '\') { $bs++; $i++ }
        if ($i -eq $Arg.Length) {
            Append-Backslashes -Builder $sb -Count ($bs * 2)
            break
        }
        if ($Arg[$i] -eq '"') {
            Append-Backslashes -Builder $sb -Count ($bs * 2 + 1)
            [void]$sb.Append('"')
        } else {
            Append-Backslashes -Builder $sb -Count $bs
            [void]$sb.Append($Arg[$i])
        }
        $i++
    }
    [void]$sb.Append('"')
    return $sb.ToString()
}

function Invoke-StatExe {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [string[]]$ArgumentList = @(),

        [string]$WorkingDirectory
    )

    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $FilePath
        $quoted = @($ArgumentList | ForEach-Object { Quote-StatArg -Arg ([string]$_) })
        $psi.Arguments = ($quoted -join ' ')
        $psi.UseShellExecute = $false
        $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        if ($WorkingDirectory) { $psi.WorkingDirectory = $WorkingDirectory }

        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $psi
        if (-not $p.Start()) {
            return [PSCustomObject]@{ ExitCode = -1; StdOut = ''; StdErr = 'Failed to start process.' }
        }
        # Asynchronous reads avoid pipe-buffer deadlock on large output.
        $outTask = $p.StandardOutput.ReadToEndAsync()
        $errTask = $p.StandardError.ReadToEndAsync()
        $p.WaitForExit()
        $stdOut = $outTask.Result
        $stdErr = $errTask.Result
        $code = $p.ExitCode
        $p.Dispose()

        return [PSCustomObject]@{
            ExitCode = $code
            StdOut   = $stdOut
            StdErr   = $stdErr
        }
    }
    catch {
        return [PSCustomObject]@{ ExitCode = -1; StdOut = ''; StdErr = $_.Exception.Message }
    }
}
