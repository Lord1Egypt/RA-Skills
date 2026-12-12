# 헌장 확인: 헌장 파일의 지문(SHA-256)이 처음 새긴 지문과 같은지 본다.
# 처음 한 번 지문 새기기:  powershell -NoProfile -File check_charter.ps1 -Charter CHARTER.md -Init
# 평소 확인:               powershell -NoProfile -File check_charter.ps1 -Charter CHARTER.md
# 지문 파일 기본 위치는 "<헌장>.sha256". -Proof 로 다른 곳을 지정할 수 있다.
# 종료 코드: OK=0, CHANGED=1, MISSING=2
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
if (-not (Test-Path -LiteralPath $Charter)) { "MISSING  헌장 파일이 없음: $Charter"; exit 2 }
$got = LfHash $Charter
if ($Init) {
  if (Test-Path -LiteralPath $Proof) { "REFUSED  지문 파일이 이미 있음. 덮어쓰지 않음: $Proof"; exit 3 }
  $line = "sha256_lf: $got"
  [IO.File]::WriteAllText($Proof, "$line`n", (New-Object Text.UTF8Encoding($false)))
  "STAMPED  지문을 새김 ($($got.Substring(0,12))…) -> $Proof"
  exit 0
}
if (-not (Test-Path -LiteralPath $Proof)) { "MISSING  지문 파일이 없음: $Proof  (먼저 -Init)"; exit 2 }
$want = ((Get-Content -LiteralPath $Proof -Encoding UTF8 | Where-Object { $_ -like 'sha256_lf:*' }) -split ':\s*')[1].Trim()
if ($got -eq $want) { "OK       헌장 그대로 (sha256 $($want.Substring(0,12))…)"; exit 0 }
"CHANGED  헌장이 바뀜! 지금 $($got.Substring(0,12))… / 처음 $($want.Substring(0,12))…"
"         함께하는 사람에게 먼저 알리고, 아무것도 고치지 말 것."
exit 1
