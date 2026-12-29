---
name: cloud-nat-crossaz-xfer-audit
display_name: "云端 NAT 网关、VPC 对等与跨可用区（Cross-AZ）隐形流量费审计与架构省钱测算器"
version: "1.0.0"
description: "Audit monthly NAT, peering, load balancer and public hairpin charges and estimate endpoint and AZ-local routing ROI."
description_zh: "从单区域月度流量矩阵复核双端费用，估算端点和区内路由改造收益。"
---
# 云网络流量费审计

适用于月账单异常、服务拓扑复核与改造预算。仅供辅助测算，不构成最终审计结论。
所有阈值、演示价格及方案假设均为拟议 / PENDING_POLICY_PARAM。离线运行，需自行核实合同单价及可达性。

## 使用示例

在技能目录用 Python 3.10+ 运行。将下方 JSON 保存为 flow.json。

~~~text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input flow.json --format json --strict-exit
~~~

--demo 与 --input 必选其一。--format 取 json 或 md（默认）。
成功生成报告时默认返回 0。加 `--strict-exit` 后，含 CRITICAL 返回 2，无告警或仅 WARNING 返回 0。路径与可改造标记冲突时，严格模式返回 2，普通模式返回 1。参数或其他输入错误均返回 1。

~~~json
{
  "rates": {"nat_hour":"0.3","nat_gb":"0.32","az_gb":"0.07","public_gb":"0.5"},
  "gateways": [{"id":"G","hours":720}],
  "flows": [
    {"id":"A1","src":"应用","dst":"归档","src_az":"A","dst_az":"A","route":"nat","gateway":"G","target":"storage","gb":800,"movable":true},
    {"id":"A2","src":"应用","dst":"消息","src_az":"A","dst_az":"B","route":"peer","target":"service","gb":500,"movable":true},
    {"id":"A3","src":"应用","dst":"检索","src_az":"A","dst_az":"A","route":"public","target":"service","gb":100,"movable":true}
  ],
  "thresholds": {"storage_gb":1000,"chatter_gb":500},
  "plans": {"local":{"setup":100},"private":{"monthly":10,"per_gb":"0.1"}}
}
~~~

示例仅触发 AZ_CHATTER，月账单 592.00 元，改造后每月 236.00 元，首月净省 256.00 元，首年净省 4172.00 元。

将 A2 的 dst_az 改为 A 后，同区 peer 与 `movable=true` 冲突。改为 `movable=false` 即可保留该路径，严格模式返回 0。
遇到值冲突或输入错误时，诊断写入标准错误，标准输出为空。CRITICAL 告警仍输出完整报告。

## JSON 输入

UTF-8（可带 BOM），对象不接受重复或未知键。除注明可选外均必填。
金额单位元，流量 GB。非负普通十进制数字或数字串，整数部分 1 至 18 位，小数最多 9 位，
负零归零，禁用指数、布尔数值及非有限值。标识符限 1 至 64 个英文字母、数字、汉字（一至鿿）、下划线、
点或短横线，首位不能为点或短横线。大小写敏感。字段名和字符串值均不允许 C0、DEL 或 C1 控制字符。

- rates 为单价对象，nat_hour 为每网关小时价，nat_gb、az_gb、public_gb 分别为 NAT 处理、跨区单端、公网回绕每 GB 单价。
- gateways 与 flows 均为对象数组，各限十万条，不能同时为空。id 在各自数组内唯一。
  网关含 id、hours（月计费小时，正数且至多 744）。
- flows 每行含 id、src、dst（服务标识符）、src_az、dst_az（区标识符）、route、target、gb、movable。
  route 为 nat、public、peer（VPC 对等）、lb（负载均衡）、direct、endpoint 之一。仅 nat 必须且允许提供 gateway 引用已有网关 id。
  target 为 storage、registry、api、service、other 之一，前三者为同区域对象存储、镜像仓库、云 API。
  movable 为布尔值，true 表示已确认整行可按下表改造。若无适用方案却填 true，视为值冲突。false 表示保留原路径。部分可迁移请拆行。
- 可选 thresholds 对象允许分别覆盖正数 storage_gb、chatter_gb，默认见下表。
- 可选 plans 对象可含 endpoint、local、private。每项是对象，可填 monthly（月固定费）、
  per_gb（改造后每 GB 费用）、setup（一次投入）。缺省费用均为零，已填固定费和投入即使无流量也计入。
  免费网关端点可用零成本，收费接口端点请填实际成本，混合方案可填合计月费。

## 规则与边界

每行表示一个单向计费段，反向另列，勿重复导入两端日志。不同区按 GB × az_gb × 2 收费，同区为零。
另按路由分别计 nat 或 public 费用。网关小时费逐网关计一次且保留。每行最多归属一个方案。

|方案|movable 为 true 的适用条件|月毛节省|
|---|---|---|
|endpoint|nat 至 storage、registry 或 api|NAT 处理费|
|local|不同区的 peer、lb 或 direct|双端跨区费|
|private|public 至 service|公网回绕费|

|告警|低于阈值|等于或超过阈值|
|---|---|---|
|NAT_STORAGE，默认 1000 GB|无|可改造 storage 全月汇总，nat_gb 为正时 CRITICAL|
|AZ_CHATTER，默认 500 GB|无|local 按无序服务对合并各区双向流量，az_gb 为正时 WARNING|

LB_BOTH_SIDES 在单行 lb 跨区费大于零时 WARNING，包括不可迁移路径。告警依据未舍入值。
方案月成本为 monthly 加迁移 GB × per_gb。首月、首年按 1、12 个月恒定用量计算。
期间投入为月成本乘月数加一次投入，净节省为毛节省乘月数减期间投入，ROI 为净节省除以期间投入乘 100，零投入返回 null。
按未舍入值汇总，再以 ROUND_HALF_UP 显示两位金额和百分数，明细显示值相加可能有尾差。

## Markdown 输出

报告包含月度账单、风险提示、流量明细和改造收益。流量 ID、服务标识符、区标识符和告警对象用行内代码显示，保留下划线等原始字符。零投入时 ROI 显示为 —。

## JSON 输出

- title、policy、disclaimer 为标题、政策标签和免责声明。thresholds 为生效的 storage_gb、chatter_gb。
  所有数值输出为十进制字符串，小时和 GB 去末尾小数零。
- gateways 按 id 映射至 hours、fee。flows 数组逐行返回 id、src、dst、src_az、dst_az、route、target、
  gateway（无则 null）、gb、action（方案名或 null）、nat、public、cross_az、total（不含网关小时费）。
- monthly 含 hourly、nat、public、cross_az、baseline（当前合计）、proposed（改造后月费，不含一次投入）。
- alerts 数组含 level、code、subject（storage、服务对或流量 id）、gb、message。
- plans 下 endpoint、local、private 各含迁移量 gb 和收益字段。combined 为合并收益，按合计投入重新算 ROI。
  收益字段为 gross（月毛节省）、recurring（月成本）、setup、month_net、month_roi_pct、year_net、year_roi_pct。

## 限制与资源索引

只接受同区域、同月、同计价口径的汇总。无时间序列或跨区域推断。双端费为输入模型假设，
不自动识别豁免、阶梯折扣、重复日志、负载均衡自身处理费或故障切换成本。改造前核实容灾与端点支持情况。

- engine.py 提供离线 CLI 与脱敏演示。
- test_engine.py 提供标准库单元与命令行回归测试。
