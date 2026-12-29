---
name: ar-aging-ecl-provision-calc
display_name: "应收账款账龄分层、信用逾期预警与预期信用损失（ECL）坏账准备金精确复算器"
version: "1.0.0"
description: "Reconcile open receivables, recalculate matrix and individual ECL, and flag credit risks offline."
description_zh: "按截止日复核应收明细、账龄矩阵、单项减值和已提准备，检查授信与未核销款项。"
---
# 应收账款账龄分层、信用逾期预警与预期信用损失（ECL）坏账准备金精确复算器

用于月结对账、信用复核和 IFRS 9 / CAS 22 相关 ECL 工作底稿复算。
仅作辅助复算，不构成最终审计结论或入账建议。
费率、授信及预警口径均为拟议 / PENDING_POLICY_PARAM。
使用者须自行验证分组、历史损失率、前瞻调整与单项评估依据。工具不估计这些参数，不判断准则合规性。

## 使用示例

Python 3.10+，在技能目录运行。将下方 JSON 保存为 UTF-8 的 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必选且互斥 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md。
输入或参数错误返回 1，错误写入 stderr。有效报告默认返回 0。
指定 `--strict-exit` 且存在 CRITICAL 时返回 2，只有 WARNING 仍返回 0。演示含两项 CRITICAL。

```json
{
  "cutoff": "2026-06-30",
  "control_balance": "1000.00",
  "booked_allowance": "155.00",
  "credit_sales": 3000,
  "period_days": 90,
  "rates_pct": {
    "not_due": 0.5, "1-30": 1, "31-60": 3, "61-90": 5,
    "91-180": 10, "181-365": 30, ">365": 80
  },
  "customers": [
    {"customer_id": "A", "credit_limit": 800},
    {"customer_id": "B", "credit_limit": 300, "assessment": "distressed",
     "individual_pct": 75, "unapplied_cash": 0, "credit_memo": 0}
  ],
  "invoices": [
    {"invoice_id": "I1", "customer_id": "A", "issue_date": "2026-06-01",
     "due_date": "2026-06-30", "balance": 800},
    {"invoice_id": "I2", "customer_id": "B", "issue_date": "2026-04-01",
     "due_date": "2026-05-31", "balance": 200}
  ]
}
```

示例应提 154.00 元，差额 provision_gap 为 -1.00 元，DSO 为 30.00 天，集中度 80.00%，仅 I2 逾期，严格模式返回 0。

## 输入契约

顶层字段如示例，全部必填。拒绝重复键、额外字段、空值、布尔值及非有限数。数值字段无论使用 JSON 数字还是字符串，均拒绝科学计数法。
字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F）。
数值用普通十进制 JSON 数字或字符串，整数部分最多 16 位。金额同币种、单位元，范围 0 至 10^15，最多两位小数。
百分数为 0 至 100，最多六位小数，1 表示 1%。编号区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，仅传脱敏编码。

- cutoff 为截止日。control_balance 为未扣准备的应收控制账户余额，booked_allowance 为已提准备正向金额。
- credit_sales 为期间净赊销额，period_days 为 1 至 366 的整天数，最多两位小数且小数部分须为零。
- rates_pct 为示例中七个固定键对应的历史损失率，无内置生产费率。
- customers 与 invoices 均为数组，各允许 0 至十万条。空数组可表示无余额快照。
- 客户必填唯一 customer_id、credit_limit 授信额。可选 unapplied_cash 未核销收款、credit_memo 未核销贷项，默认均为零。
  assessment 默认 matrix，禁止传 individual_pct。选 distressed（困境）或 litigation（涉诉）须传 individual_pct，替代该客户全部发票矩阵率。
- 发票五字段均必填。invoice_id 全局唯一，customer_id 须存在，balance 是截止日未结正余额。
  日期严格为 YYYY-MM-DD。issue_date 不晚于 due_date 和 cutoff，到期日可在未来。

## 规则与边界

|条件|处理|
|---|---|
|截止日减到期日 ≤ 0|dpd 为 0，归 not_due|
|正日历天数|dpd 为实际差值，按 1-30、31-60、61-90、91-180、181-365 闭区间或 >365 分层，每票 WARNING OVERDUE|
|单票应提|余额 × 适用率 ÷ 100，ROUND_HALF_UP 到分后汇总，分层含单项|
|明细合计小于或大于总账|CRITICAL CONTROL_MISMATCH，相等通过|
|应提大于已提|CRITICAL UNDER_PROVISION，小于或等于不报警|
|客户合计大于授信|WARNING LIMIT_EXCEEDED，等于或低于不报警|
|未核销收款、贷项各自大于零|分别 WARNING UNAPPLIED_CASH、CREDIT_MEMO，不抵减明细或总账|
|DSO|期末明细合计 × 期间天数 ÷ 净赊销额，零赊销返回 null 并 WARNING NO_SALES|
|最大单户集中度|最大单户余额 × 100 ÷ 明细合计，并列不相加，零余额返回 null 和空名单|

DSO 与集中度最终按 ROUND_HALF_UP 保留两位。对账差异不阻断复算，指标仍以输入明细为准。
Markdown 表格仅将账龄分层字段 `bucket` 的 `not_due` 显示为“未逾期”。客户和发票编号即使为 `not_due` 也原样保留。
客户表、发票表、风险提示和最大客户名单中的编号按 GFM 规则转义。仅当下划线两侧均为英文字母或数字时才省略反斜杠。
例如，源码中的 `A-\_B\_` 和 `I-\_\_X\_\_` 渲染为 `A-_B_` 和 `I-__X__`，与 `A-B` 和 `I-X` 可区分。JSON 中的编号和预警消息保留原值。
仅处理单一快照，不推断历史核销、汇率、收款分配或折现。

## JSON 输出

全部数值为定点字符串，金额固定两位，天数 dpd、period_days 为整数字符串。除下述可空项外均有值。

- title、policy、disclaimer 为标题、拟议标识和免责声明。cutoff、control_balance、booked_allowance、credit_sales、period_days 回显复核依据。
- ledger_balance 明细合计，control_difference 明细减总账，required_ecl 应提，provision_gap 应提减已提。
- dso_days、concentration_pct 可为 null。top_customer_ids 为升序并列编号数组，top_balance 为最大单户余额。
- buckets 七行，每行含 bucket、rate_pct（矩阵率）、balance、ecl。
- customers 每行含 customer_id、credit_limit、unapplied_cash、credit_memo、assessment、individual_pct（矩阵时 null）、balance、overdue（逾期余额）、ecl。
- invoices 每行含 invoice_id、customer_id、issue_date、due_date、balance、dpd、bucket、assessment、rate_pct（适用率）、ecl。
- alerts 为数组，每项含 level（WARNING 或 CRITICAL）、code（见规则表）、message（中文说明）。

## 资源索引

- `engine.py` 离线 CLI 与演示数据
- `test_engine.py` 边界、异常及命令行回归测试，均在当前 Python 进程内运行
- `SKILL.md` 参数契约与使用示例
