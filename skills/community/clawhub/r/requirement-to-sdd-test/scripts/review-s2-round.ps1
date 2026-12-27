param([Parameter(Mandatory=$true)][string]$File,[string]$Signal='')
$ErrorActionPreference='Stop'
$g=Get-Content -LiteralPath $File -Raw -Encoding UTF8|ConvertFrom-Json
if($g.prdFreeze){& "$PSScriptRoot/check-prd-freeze.ps1" -Project (Get-Item -LiteralPath $File).DirectoryName -Expected $g.prdFreeze | Out-Null}
$c=& "$PSScriptRoot/classify-s2.ps1" -Data $g
try{$gate=& "$PSScriptRoot/check-s2.ps1" -File $File -Signal $Signal}catch{$gate="HOLD $($_.Exception.Message)"}
$action=if($c.questions.Count){'ASK'}elseif($c.issues.Count -or $gate -like 'HOLD*'){'REVIEW'}elseif($gate -like 'WAIT*'){'WAIT'}elseif($gate -like 'PASS*'){'PASS'}else{'REVIEW'}
$lines=@(foreach($q in $c.questions){"$($q.id) $($q.question)  A. $($q.recommendation)  B. $($q.alternative)"})
if($action -eq 'REVIEW' -and !$c.issues.Count){$c.issues=@($gate)}
[pscustomobject]@{action=$action;next=(@{ASK='本轮一次发出全部问题';REVIEW='本轮继续处理 issues 后重跑，不得只报状态';WAIT='核对语义后等待明确推进';PASS='核对原始指令与语义证据'})[$action];prompt=$lines -join [Environment]::NewLine;questions=$c.questions;issues=$c.issues;followUp=$c.followUp;gate=$gate}
