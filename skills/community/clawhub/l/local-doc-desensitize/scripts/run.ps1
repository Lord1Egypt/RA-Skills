$ErrorActionPreference = 'Stop'
# local-doc-desensitize fixed entry point (host contract: never rename).
# Flow follows the AIPC local-skill authoring guide: env bootstrap -> client.
# Hardware note: unlike Marvis-only skills there is no platform.exe gate here;
# the skill intentionally degrades (OpenVINO -> ONNX -> text-only) instead of
# blocking non-AIPC machines. Exit 1 is reserved for "environment unusable"
# (no interpreter / dependency install failed), matching the guide's
# "platform unsupported" semantics.
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

$VenvPython = & (Join-Path $ScriptDir 'install-env.ps1')
if (-not $VenvPython -or -not (Test-Path $VenvPython)) {
    exit 1
}

& $VenvPython (Join-Path $ScriptDir 'run.py') @args
exit $LASTEXITCODE
