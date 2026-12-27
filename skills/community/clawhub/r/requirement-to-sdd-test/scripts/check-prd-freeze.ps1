param([Parameter(Mandatory=$true)][string]$Project,[string]$Expected)
$ErrorActionPreference='Stop'
$lines=@(Get-ChildItem -LiteralPath $Project -File -Filter '03_PRD*.md' | Sort-Object Name | ForEach-Object { $_.Name + '=' + (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash })
# v1.24.0 include baseline attachments
$lines+=@(Get-ChildItem -LiteralPath $Project -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'readiness.json') } | ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -File -Recurse | Where-Object { $_.Extension -in '.json','.md','.yaml','.py' } } | Sort-Object FullName | ForEach-Object { $_.FullName.Substring($Project.Length) + '=' + (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash })
$sha=[Security.Cryptography.SHA256]::Create()
try{$hash=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($lines -join "`n")))).Replace('-','')}finally{$sha.Dispose()}
if($PSBoundParameters.ContainsKey('Expected') -and $hash -ne $Expected){throw 'PRD baseline changed during S2'}
$hash
