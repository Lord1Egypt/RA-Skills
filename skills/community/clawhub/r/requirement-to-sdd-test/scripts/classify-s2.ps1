param([Parameter(Mandatory=$true)]$Data)
$ErrorActionPreference='Stop'
Set-StrictMode -Off
$questions=[ordered]@{};$review=@();$deferred=@()
function Add-Decision($id,$question,$a,$b){
 if(!$questions.Contains($id)){$questions[$id]=[pscustomobject]@{id=$id;question=$question;recommendation=$a;alternative=$b;status='待确认';answer=''}}
}
foreach($q in $Data.businessQuestions){
 if($q -and ($q.status -notin '已确认','不适用' -or [string]::IsNullOrWhiteSpace($q.answer))){$questions[$q.id]=$q}
}
foreach($r in $Data.rules){
 if($r.status -eq '一致'){continue}
 if($r.status -in '待决策','业务冲突','待用户确认','待确认'){
  $title=if($r.question){$r.question}else{"$($r.id)：$($r.counterexample) 时应如何处理？"}
  $a=if($r.recommendation){$r.recommendation}else{$r.expected}
  $b=if($r.alternative){$r.alternative}else{'另行指定业务处理方式'}
  Add-Decision "D-$($r.id)" $title $a $b
 }else{$review+="$($r.id) $($r.status)：核对决定、反例及预期，区分规则缺口与后续实测"}
}
foreach($k in 'conflicts','blockers','unchecked'){
 foreach($v in $Data.$k){
  if($v -is [string]){
   if($v -match '^(Q[0-9]+)\b' -and $questions.Contains($Matches[1])){continue}
   if($k -eq 'conflicts' -or $v -match '^业务决策[：:]'){
    $bytes=[Text.Encoding]::UTF8.GetBytes($v)
    $id='D-'+[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($bytes),0,4).Replace('-','')
    Add-Decision $id "请确定处理口径：$v" '按最新已确认的适用规则处理' '指定例外及适用范围'
   }else{$review+="$k $v"}
  }elseif($v.kind -in 'decision','conflict' -and $v.id -and $v.question -and $v.recommendation -and $v.alternative){
    Add-Decision $v.id $v.question $v.recommendation $v.alternative
  }else{$review+="$k 需复核：$($v|ConvertTo-Json -Compress)"}
 }
}
if(!$Data.core){$review+='补齐核心能力、节点和正常/反例/失败路径'}
foreach($t in $Data.followUp){
 if(!$t){continue}
 $link=@($Data.rules|Where-Object {$_.id -eq $t.ruleId})
 if($link.Count -ne 1 -or $link[0].status -ne '一致' -or !$link[0].reviewEvidence -or $t.critical -isnot [bool] -or $t.critical -ne $false -or $t.stage -notin 'SDD','测试验收' -or !$t.task -or !$t.acceptance){
  $review+="不能转交 $($t.ruleId)：缺逻辑依据、明确去向、验收条件或存在关键风险"
 }else{$deferred+=$t}
}
[pscustomobject]@{questions=@($questions.Values);issues=$review;followUp=$deferred}


