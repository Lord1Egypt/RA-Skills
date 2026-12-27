param([Parameter(Mandatory)][string]$Prd,[Parameter(Mandatory)][string]$Html,[Parameter(Mandatory)][string]$Report)
$ErrorActionPreference="Stop"
Set-StrictMode -Version Latest
$a=Get-Content -LiteralPath $Report -Raw -Encoding utf8|ConvertFrom-Json
if((Get-FileHash -LiteralPath $Prd).Hash -ne $a.prdHash -or (Get-FileHash -LiteralPath $Html).Hash -ne $a.htmlHash){throw '文件版本变化，请重新执行实际测试'}
$ids=@('NAV','LAYOUT','DATA','ERROR','ROLE','REGRESSION')
foreach($line in (Get-Content -LiteralPath $Prd -Encoding utf8)){
 if($line -match '作废|已砍|^\|\s*~~'){continue}
 if($line -cmatch '^(?:\|\s*|\*\*)((?:FR-\d+|R-[A-Z]?\d+[a-z]?))(?=\s|\||\*)'){$ids+=$Matches[1]}
}
if($ids.Count -le 6){throw '未识别需求编号，改用人工映射，不得据此通过'}
$seen=@{};$incomplete=@()
foreach($r in $a.items){
 if(!$r.id -or $seen.ContainsKey($r.id)){throw "编号重复或空 $($r.id)"}
 $seen[$r.id]=1
 if($r.status -notin '通过','部分','未测','失败' -or !$r.observed.Trim()){throw "缺有效观察 $($r.id)"}
 if($r.status -ne '通过'){if(!$r.gap.Trim()){throw "未写缺口 $($r.id)"};$incomplete+=$r.id}
}
$missing=@($ids|Sort-Object -Unique|Where-Object {!$seen.ContainsKey($_)})
if($missing.Count){throw "缺项 $missing"}
if($incomplete.Count){Write-Output "HOLD 已登记 $($seen.Count) 项，未完全验证 $($incomplete.Count) 项：$incomplete";exit 2}
Write-Output '登记完整，仍须核实业务证据和用户确认'

