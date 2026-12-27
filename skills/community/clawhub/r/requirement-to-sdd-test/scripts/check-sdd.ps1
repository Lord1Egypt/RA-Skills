param([Parameter(Mandatory=$true)][string]$File)
$ErrorActionPreference='Stop'
$doc=Get-Content -LiteralPath $File -Raw -Encoding UTF8
$raw=$doc; $doc=$doc -replace '(?ms)^```.*?^```[^\r\n]*',''
$names='项目概述与开发边界 系统架构及技术选型 工程项目结构与模块职责 功能契约 数据模型与数据库设计 API接口定义 核心业务与交互流程 开发任务拆解与依赖关系 编码规范与工程质量要求 异常处理与风险降级 测试用例与验收标准 部署配置启动与回滚 分阶段交付与验收门禁 最终交付物清单'.Split(' ')
$m=[regex]::Matches($doc,'(?m)^## (.+)$')
if($m.Count -ne 14){throw 'Expected 14 sections'}
for($i=0;$i -lt 14;$i++){
 if(($m[$i].Groups[1].Value -replace '\s','') -ne ('{0}.{1}' -f ($i+1),$names[$i])){throw "Invalid section $($i+1)"}
}
if(($raw -split '(?m)^## 3[.]',2)[1].Split("## 4.")[0] -notmatch '├|└|[+]-'){throw 'Missing project tree'}
'STRUCTURE ONLY'

