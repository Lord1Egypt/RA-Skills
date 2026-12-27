param([Parameter(Mandatory=$true)][string]$File,[string]$Signal='')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$g=Get-Content -LiteralPath $File -Raw -Encoding UTF8 | ConvertFrom-Json
function RequireText($value){
 if($value -isnot [string] -or $value.Trim().Length -lt 2 -or $value -match '待填|待定|待核|TODO|^无$|^未测$'){throw "缺有效证据 $value"}
}
if($g.PSObject.Properties.Name -contains 'businessQuestions'){
 $qids=@{}
 foreach($q in $g.businessQuestions){
  foreach($key in 'id','question','recommendation','alternative','status'){RequireText $q.$key}
  if($qids.ContainsKey($q.id)){throw "重复业务问题 $($q.id)"}
  $qids[$q.id]=1
  if($q.status -notin '已确认','不适用'){throw "业务问题待确认 $($q.id)"}
  if($q.status -ne "已确认" -or $q.answer -notmatch "^[A-Za-z]$"){RequireText $q.answer}
 }
}
RequireText $g.baseline
RequireText $g.scope
RequireText $g.impact
foreach($k in '依赖关系','状态流转','边界条件','操作影响','逆向操作','交互一致性','异常场景'){RequireText $g.dimensions.$k}
if($g.rules -isnot [array] -or $g.rules.Count -eq 0){throw '无规则'}
$seen=@{}
foreach($r in $g.rules){
 foreach($k in 'id','decision','counterexample','expected','target'){RequireText $r.$k}
 if($seen.ContainsKey($r.id)){throw "重复 $($r.id)"}
 $seen[$r.id]=1
 if($r.status -cne '一致'){throw "未闭环 $($r.id)"}
}
foreach($k in 'blockers','conflicts','unchecked'){
 if($g.$k -isnot [array] -or $g.$k.Count -ne 0){throw "未清零 $k"}
}
if(!($g.PSObject.Properties.Name -contains 'core') -or $g.core -isnot [array] -or !$g.core.Count){throw '缺核心能力清单'}
$ids=@{}
foreach($c in $g.core){
 RequireText $c.id
 RequireText $c.goal
 if($ids.ContainsKey($c.id)){throw '核心能力重复'}
 $ids[$c.id]=1
 if($c.nodes -isnot [array] -or !$c.nodes.Count -or $c.cases -isnot [array]){throw '缺节点或案例'}
 $nodes=@{};$covered=@{}
 foreach($n in $c.nodes){
  foreach($key in 'id','input','owner','rule','output','failure','stop'){RequireText $n.$key}
  if($nodes.ContainsKey($n.id)){throw '节点重复'}
  $nodes[$n.id]=1
 }
 foreach($kind in '正常','反例','失败'){if($kind -notin $c.cases.kind){throw "缺案例 $kind"}}
 foreach($case in $c.cases){
  RequireText $case.input
  RequireText $case.expected
  if($case.path -isnot [array] -or !$case.path.Count){throw '缺执行路径'}
  foreach($step in $case.path){if(!$nodes.ContainsKey($step)){throw "未定义节点 $step"};$covered[$step]=1}
 }
 if($covered.Count -ne $nodes.Count){throw '有核心节点未推演'}
}
if($g.PSObject.Properties.Name -contains 'followUp'){
 $review=& "$PSScriptRoot/classify-s2.ps1" -Data $g
 if($review.issues.Count){throw ($review.issues -join ' / ')}
}
if($Signal -notin '下一步','进入PRD生成','可以下一步了'){return 'WAIT 等待用户明确推进'}
'PASS 结构校验通过，须核对原始指令和证据真实性'




