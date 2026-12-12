param(
    [string]$InputFile = (Join-Path $PSScriptRoot "..\examples\sample-sensitive.png"),
    [int]$Runs = 3,
    [ValidateSet("AUTO", "CPU", "GPU", "NPU")]
    [string]$Device = "AUTO",
    [switch]$Json
)

$ErrorActionPreference = "Stop"

$InputFile = (Resolve-Path $InputFile).Path
$RunScript = Join-Path $PSScriptRoot "run.ps1"
$PreviousDevice = $env:LOCAL_DOC_GUARDIAN_DEVICE
$env:LOCAL_DOC_GUARDIAN_DEVICE = $Device

try {
    if ($Runs -lt 1 -or $Runs -gt 20) {
        throw "Runs 必须在 1 到 20 之间"
    }

    # Do not reuse a resident server compiled for another device.
    & $RunScript --shutdown --format json | Out-Null

    $cold = Measure-Command { & $RunScript $InputFile --format json | Out-Null }
    $warm = @()
    for ($index = 1; $index -le $Runs; $index++) {
        $elapsed = Measure-Command { & $RunScript $InputFile --format json | Out-Null }
        $warm += [double]$elapsed.TotalMilliseconds
    }

    $average = ($warm | Measure-Object -Average).Average
    $result = [ordered]@{
        input = $InputFile
        device = $Device
        runs = $Runs
        cold_ms = [math]::Round($cold.TotalMilliseconds, 2)
        warm_ms = @($warm | ForEach-Object { [math]::Round($_, 2) })
        warm_average_ms = [math]::Round($average, 2)
        captured_at = (Get-Date).ToString("o")
    }

    if ($Json) {
        $result | ConvertTo-Json -Depth 4
    }
    else {
        Write-Output "Input: $InputFile"
        Write-Output "Device: $Device"
        Write-Output "Runs: $Runs"
        Write-Output ("First call ms: {0:N2}" -f $result.cold_ms)
        for ($index = 0; $index -lt $warm.Count; $index++) {
            Write-Output ("Warm call {0} ms: {1:N2}" -f ($index + 1), $result.warm_ms[$index])
        }
        Write-Output ("Warm average ms: {0:N2}" -f $result.warm_average_ms)
    }
}
finally {
    if ($null -eq $PreviousDevice) {
        Remove-Item Env:LOCAL_DOC_GUARDIAN_DEVICE -ErrorAction SilentlyContinue
    }
    else {
        $env:LOCAL_DOC_GUARDIAN_DEVICE = $PreviousDevice
    }
}
