---
name: construction-boq-change-calc
display_name: "工程量清单变更签证复算、±15% 综合单价调价红线与竣工结算超概算审计器"
version: "1.0.0"
description: "Reprice construction BOQ variations and check approvals, settlement ceilings and retention offline."
description_zh: "按拟议合同参数复算工程量偏差、签证金额、概算及质保金。"
---
# 工程量清单变更签证复算

适用于 GB 50500 清单计价场景的合同复核。所有阈值、审批角色、调价单价与计入规则均为**拟议 / PENDING_POLICY_PARAM**，须按项目合同及适用版本核定。仅供辅助复核，不构成最终审计结论。存在严重告警时结算仅为暂估。

## 命令

Python 3.10+，在仓库根目录运行。输入来源二选一，默认 Markdown，`--format` 可选 `json` 或 `md`，`-h` 或 `--help` 显示帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

正常输出返回 0。加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无告警仍返回 0。输入或参数错误返回 1，错误写入标准错误。演示含超概算和审批缺项。

## 输入示例 case.json

```json
{
  "contract_price": "10000.00",
  "budget": "13000.00",
  "policy": {"variance_pct": 15, "change_limit_pct": 10, "retention_pct": 3},
  "items": [
    {"item_id": "Q-A", "contract_qty": 100, "actual_qty": 120,
     "unit_price": 100, "adjusted_price": 80}
  ],
  "changes": [
    {"change_id": "V-A", "amount": 500,
     "approvals": {"contractor": true, "supervisor": true, "owner": true},
     "submitted_on": "2026-01-01", "approved_on": "2026-01-02"}
  ]
}
```

示例按 115 × 100 + 5 × 80 得 11900.00 元，再加签证 500.00 元，结算 12400.00 元，质保金 372.00 元，应付 12028.00 元。仅触发 REPRICED。

## 输入约束

UTF-8 JSON 对象，允许 BOM。拒绝重复键和未列字段。数值可用普通十进制数或等价字符串，整数部分最多 16 位，绝对值不超过 10 的 15 次方。拒绝指数、非有限值、布尔值及空白字符串。金额和单价以元计，最多两位小数，数量和百分数最多六位，15 表示 15%。负零归零。除签证金额外均非负。

|字段|类型与要求|
|---|---|
|contract_price, budget|必填正数，合同总价与批准概算|
|policy|可选对象，三个字段均可省略，拟议 / PENDING_POLICY_PARAM|
|policy.variance_pct|默认 15，严格介于 0 与 100 之间|
|policy.change_limit_pct, policy.retention_pct|默认分别为 10、3，均在 0 至 100 闭区间|
|items|必填对象数组，1 至 10000 行，可仅列受影响清单。原合价之和不得超过合同价|
|item_id, contract_qty, actual_qty, unit_price|每行必填编号、正合同量、非负实际量、正原单价。清单编号重复为输入错误|
|adjusted_price|行内可选正数，拟议调价单价。越界且有调价量时须提供有效值才能通过复核|
|changes|必填对象数组，0 至 10000 行，仅列未在清单量价中反映的独立签证|
|change_id, amount, approvals|每单必填编号、有符号金额和审批对象。增加为正，扣减为负|
|approvals 内 contractor, supervisor, owner|施工、监理、建设三方分别用布尔值表示，缺键或 false 视为缺批|
|submitted_on, approved_on|可选提交日、审批日，YYYY-MM-DD 有效日期。有审批日必须有提交日，允许同日，禁止倒序。日期不代替审批状态|

两种编号分别去重，限 1 至 40 位 ASCII 字母、数字、下划线、连字符，以字母开头，统一转大写。请仅输入脱敏代码。

## 规则与边界

拟议 / PENDING_POLICY_PARAM。设合同量 Q，实际量 A，偏差率为 (A − Q) / Q × 100%，容差量 B = Q × variance_pct / 100。使用 Decimal 精确比较，不依赖报告显示精度。

|条件|处理及告警|
|---|---|
|Q − B ≤ A ≤ Q + B|NORMAL，全量原价，含两个等号|
|A > Q + B|EXCESS，Q + B 按原价，仅超出量按低于原价的单价|
|0 < A < Q − B|REDUCED，剩余全量按配置单价，方向由合同确定|
|A = 0|REDUCED，金额零，WARNING ZERO_QUANTITY|
|有调价量|有效则 WARNING REPRICED，缺价或增量调价未降低则 CRITICAL PRICE_CONFLICT，该段暂用原价|
|签证重复或缺批|分别 CRITICAL DUPLICATE_CHANGE（逐行）或 MISSING_APPROVAL，重复整组和缺批单均不进结算|
|非重复签证绝对额之和 / 合同价超过签证上限|CRITICAL CHANGE_LIMIT，含缺批申报，防止正负抵消。等于或低于不告警|
|结算总额超过概算|CRITICAL OVER_BUDGET，扣留前比较，等于或低于不告警|

原合价及复算额分别逐行 ROUND_HALF_UP 到分，分段先相加再舍入。结算 = 合同价 + 各行复算额与原合价之差合计 + 计入签证净额，负结算为输入错误。质保金 = 结算 × 质保金率 / 100，四舍五入到分。应付 = 结算 − 质保金。未列合同部分保持原值。工具不核实签章真伪、跨清单与签证的业务重叠、已付款或税费差异。

## JSON 输出

所有数值为无指数十进制字符串，金额及单价固定两位，计算百分数舍入至六位，零百分数可显示为 0。布尔值与 null 保留 JSON 类型。

- 根对象的 policy_status、disclaimer 为参数标识与免责声明，policy 含生效的 variance_pct、change_limit_pct、retention_pct。contract_price、budget 为输入金额。
- items 数组每行含 item_id、contract_qty、actual_qty、variance_pct（实际偏差百分数）、mode、regular_qty（原价量）、unit_price、adjusted_qty（应调价量）、adjusted_price（申报价，未填为 null）、applied_price（调价段实际采用价，无该段为 null）、contract_amount（原合价）、amount（复算额）、difference（差额）。
- changes 数组每行含 change_id、amount、missing_roles（缺批角色字符串数组）、duplicate（是否重复）、included（是否计入结算）。
- boq_delta 为清单总差额，gross_changes 为非重复签证绝对额合计，change_ratio_pct 为其占合同价百分数，included_changes 为计入净额。settlement、over_budget、retention、payable 分别为结算、非负超概算额、质保金、扣留后应付。
- alerts 为告警数组，每项含 level（WARNING 或 CRITICAL）、code（见边界表）、ref（编号或项目级 null）、message（中文说明）。
