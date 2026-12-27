---
name: ops-scorecard-penalty-audit
description: 运维外包百分制考核扣分预警、第三方免责举证与阶梯扣款核算器。Offline SLA scorecard, evidence checks, stepped deductions and payment readiness.
---

# 运维外包百分制考核扣分预警、第三方免责举证与阶梯扣款核算器

版本 1.0.0，Python 3.10+，仅标准库。适用于月度自评、故障归责、阶段验收和结算前复核。每次传入完整快照重新计算，不保存历史。演练数据均为虚构。

## 从仓库根目录运行

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

二选一指定输入，默认中文 Markdown。有效报告默认退出 0。严格模式 OK / WARNING 返回 0，CRITICAL（含冲突）返回 2。无效输入返回 1，错误写入标准错误流。

## JSON 输入

```json
{
  "mode": "contract",
  "contract_total": "100000.00",
  "cap_pct": "20",
  "prior_penalty": "0",
  "events": [
    {"id":"A","rule":"l1_resolution","units":3},
    {"id":"B","rule":"l2_response","units":1,"cause":"telecom",
     "evidence":{"ticket":"TK-B","carrier_notice":"NT-B",
                 "start":"2026-01-01T01:00:00Z","end":"2026-01-01T02:00:00Z"}}
  ],
  "acceptance":{"stage":"final","signed":true,"invoice":true,"accepted":true,
                "paid":"50000","deployed":true,"households":20000,"months":15,"ops_months":12}
}
```

本例 85 分，扣 5000 元，可放尾款 45000 元。拟议按期模型示例：

```json
{
  "mode":"period","contract_total":"100000","period_fee":"8000",
  "events":[{"id":"C","dimension":"availability","points":"11.50"}],
  "caps":{"availability":"15"},
  "acceptance":{"stage":"period","signed":true,"invoice":true,"accepted":true,"paid":"0"}
}
```

- 必填 mode、contract_total（正数元，最高 999999999999.99 元）、events（数组可空）、acceptance。仅 period 必填 period_fee（正数且不超过合同额）。拒绝未知或重复键。数字用非负十进制字符串或 JSON 数字，整数部分最多 12 位，小数最多两位。金额按元，百分数用百分数值，Decimal 金额四舍五入 ROUND_HALF_UP 到分。
- 可选 weights 为当前七个维度的完整正权重对象，合计必须 100。caps 为部分或全部维度扣分上限对象，范围 0 至权重，默认各自权重。先剔除免责，再逐维汇总计责并封顶。
- 可选 cap_pct 为合同额累计扣款上限百分数，默认 100。prior_penalty 为本次之前已占用上限的其他扣款金额，默认 0，不得包含本次，不重复抵减本次应付。termination_score 默认 60，两种百分制参数均限 0 至 100。fault_levels 为 JSON 整数，默认 3，填 4 会报分级冲突，禁止自动映射。
- 每条事件必填唯一 id（大写字母开头，后接大写字母、数字或短横线，共 1 至 32 位）。同一 id 只对首条计分并判断举证缺件和冲突。后续记录仍校验字段格式，台账标记 duplicate，missing 为空数组。重复本身触发 CRITICAL 级 DUPLICATE 并暂停放款，等待人工复核。
- contract 另填 rule 和正整数 units，period 另填 dimension 和正数 points（已核定原始扣分）。period 维度与默认权重为 response 响应时效 20、availability 可用性 20、inspection 巡检 15、security 安全 15、change 变更合规 10、documentation 文档 10、satisfaction 满意度 10。

### 合同计分规则

|维度与满分|rule 与每单位扣分|
|---|---|
|records 10|report_day 报告记录逾期每项每天 0.5|
|staff 10|absence 无故迟到早退缺勤每人次 0.1|
|response 20|same_day 当日超时每天 0.1，specified_day 指定日期、process_day 流程违规每天各 0.2|
|complaints 20|complaint 核实投诉每次 1，criticism 批评每次 5|
|plan 5|no_plan 缺方案 5，poor_plan 不合理 0.5|
|inspection 15|inspection_day 逾期或质量不达标每天 0.5|
|fault 20|l1_occurrence、l2_occurrence 每次 5、2。l1_response、l2_response、l3_response 超时响应每逾期日 5、2、1。将 response 换成 resolution 表示处理超时，同费率，可分条重复计日|

### 举证与验收

可选 cause 默认 self，无 evidence。第三方 evidence 对象需提供 ticket、start、end 和一份通知。时间严格采用示例 UTC 秒格式，结束须晚于开始。工单和通知用不同脱敏代号，格式同 id。cloud、host、upstream 分别指云、主机、上游系统，填 provider_notice。telecom 基础网填 carrier_notice。force_majeure 不可抗力填 official_notice。缺件暂计责并暂停放款，逆序或同一代号报冲突，格式错误为无效输入。

acceptance 必填 stage、signed（已签约）、invoice（已有本阶段合规等额发票）、accepted（本阶段验收合格），后三者布尔型，另必填 paid（合同累计已付，按期模式仅本期已付）。签约及部署须传空事件数组。

|阶段|追加必填字段与放款条件|
|---|---|
|contract / signing|签约开票后，合同额 50% 减已付，无需验收|
|contract / deployment|months 签约后月数、households 整数接入户数、deployed 布尔部署验收结果。本阶段不付款。未签约、接入不足 20000 户或部署验收未通过会触发 HOLD。超过 3 个月报 CRITICAL|
|contract / final|同部署字段，另填 ops_months 实际运维月数。总期至少 15 个月、运维至少 12 个月、部署通过、至少 20000 户、签约验收开票齐备|
|period / period|签约、本期验收和开票齐备|

### 结算边界

|得分|合同总额模式|按期服务费模式（拟议）|分数风险|
|---|---|---|---|
|≥90|优秀，扣 0%|扣 0%|OK|
|≥80 且 <90|良好，扣 5%|扣 5%|WARNING|
|≥70 且 <80|一般，扣 15%|扣 15%|CRITICAL|
|<70|不合格，返还全部已付，尾款为零，不受扣款上限限制|拟扣 100%，暂停放款|CRITICAL|

低于解约复核线另报 CRITICAL。实扣取基数乘档位费率和剩余累计额度的较小值，最低零。历史超限、超付或验收矛盾须复核。期末及按期可付为基数减实扣再减已付，最低零。重扣预警本身不禁止合格结算，异常冲突、解约复核、缺件或不合格均暂停。

## JSON 输出

根对象含 skill_id、version、mode、policy、severity、score、grade、termination_score。数值均为两位小数字符串。Markdown 中的分数、复核线、费率和金额也保留两位小数。两种格式均通过 policy 提示拟议参数及人工复核要求，报告非最终审计结论。

- dimensions 按维度键列出 label、weight、cap、liable 责任原分、exempt 免责分、deducted 实扣、score 得分。
- events 数组逐条列出 id、dimension、rule、cause、points、status（liable / exempt / duplicate）、missing 缺件名数组。
- penalty 含 base、rate_pct（合同退款时为 null）、gross、cap、prior、applied、cumulative，依次为基数、费率、应扣、累计上限、历史、实扣、累计。
- payment 含 stage、paid、refund、ready 布尔值、release 可放款额、blockers 原因数组。findings 数组元素含 severity、code、detail。blockers 中的“部署验收不触发付款”仅作说明，单独出现时不告警。其余原因（含异常待复核、解约风险待复核）汇总到一条 WARNING 级 HOLD 的 detail 中，已有 CRITICAL 时总等级保持 CRITICAL。

## 限制

PENDING_POLICY_PARAM（拟议）包括按期模型、权重或封顶调整、累计上限、解约分数、证据清单及缺件暂停、不可抗力免责。需按合同确认。引擎只检查申报字段，不鉴真、不推断因果、不自动认定解约。按期原始分由上游核定。验收结果应涵盖部署测试、链路及相关测评配合等线下材料。未推算工作日到账时间、其他违约赔偿或争议处理结果。
