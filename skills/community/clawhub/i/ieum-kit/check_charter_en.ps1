# Charter check: compares the charter file's SHA-256 fingerprint with the one stamped at the start.
# Stamp once:   powershell -NoProfile -File check_charter_en.ps1 -Charter CHARTER.md -Init
# Check:        powershell -NoProfile -File check_charter_en.ps1 -Charter CHARTER.md
# Fingerprint file defaults to "<charter>.sha256". Use -Proof to put it elsewhere.
# Exit codes: OK=0, CHANGED=1, MISSING=2
param(
  [Parameter(Mandatory=$true)][string]$Charter,
  [string]$Proof,
  [switch]$Init
)
if (-not $Proof) { $Proof = "$Charter.sha256" }
function LfHash($p) {
  $b = [IO.File]::ReadAllBytes($p)
  $s = [Text.Encoding]::UTF8.GetString($b) -replace "`r`n", "`n"
  $sha = [Security.Cryptography.SHA256]::Create()
  ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($s)) | ForEach-Object { $_.ToString('x2') }) -join ''
}
if (-not (Test-Path -LiteralPath $Charter)) { "MISSING  charter file not found: $Charter"; exit 2 }
$got = LfHash $Charter
if ($Init) {
  if (Test-Path -LiteralPath $Proof) { "REFUSED  fingerprint file already exists, not overwriting: $Proof"; exit 3 }
  $line = "sha256_lf: $got"
  [IO.File]::WriteAllText($Proof, "$line`n", (New-Object Text.UTF8Encoding($false)))
  "STAMPED  fingerprint stamped ($($got.Substring(0,12))...) -> $Proof"
  exit 0
}
if (-not (Test-Path -LiteralPath $Proof)) { "MISSING  fingerprint file not found: $Proof  (run -Init first)"; exit 2 }
$want = ((Get-Content -LiteralPath $Proof -Encoding UTF8 | Where-Object { $_ -like 'sha256_lf:*' }) -split ':\s*')[1].Trim()
if ($got -eq $want) { "OK       charter unchanged (sha256 $($want.Substring(0,12))...)"; exit 0 }
"CHANGED  charter has changed! now $($got.Substring(0,12))... / original $($want.Substring(0,12))..."
"         Tell the person you work with first. Change nothing."
exit 1
