---
name: contract-penalty-milestone-calc
display_name: 政企合同延迟违约金、分期付款里程碑与履约保证金无息退还对账核算器
version: "1.0.0"
description: Reconcile delivery penalties, payment milestones, buyer interest and interest-free performance bond refunds offline.
description_zh: 按合同台账核算交付违约金、付款前置条件、买方逾期利息及保证金缴退期限，提示解除权复核事项。
examples_zh:
  - 核对交付逾期与过错赔偿叠加后是否超过约定上限
  - 排查验收、开票、分期付款及质保期满后的无息退还
---

# 政企合同延迟违约金、分期付款里程碑与履约保证金无息退还对账核算器

适用于交付延期、分期结算及质保期满对账。全部参数（含覆盖值）均为**拟议 / PENDING_POLICY_PARAM**。仅供辅助筛查，不构成最终审计或法律意见。解除权须结合合同及证据复核。

## 调用

在仓库根目录使用 Python 3.10+。仅依赖标准库，离线处理，报告输出到标准输出。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input example.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，无风险或仅 WARNING 退出 0。参数、文件或输入无效时退出 1，错误写入标准错误。以上三条命令预期依次退出 2、0、0。

## 输入示例 example.json

```json
{
  "price": "100000.00",
  "signed_on": "2025-01-06",
  "as_of": "2026-03-31",
  "delivery_due": "2025-02-01",
  "delivered_on": "2025-02-01",
  "fault": false,
  "ip_encumbered": false,
  "policy": {"lpr_daily_pct": "0.01"},
  "milestones": [
    {
      "id": "M1", "pct": "40.00", "due_on": "2025-01-20",
      "paid_on": "2025-01-20", "invoice_required": true,
      "invoice_on": "2025-01-18", "acceptance_required": false,
      "acceptance_on": null
    },
    {
      "id": "M2", "pct": "60.00", "due_on": "2025-02-10",
      "paid_on": "2025-02-10", "invoice_required": true,
      "invoice_on": "2025-02-09", "acceptance_required": true,
      "acceptance_on": "2025-02-05"
    }
  ],
  "bond": {
    "submitted_on": "2025-01-27", "deposited": "10000.00",
    "warranty_end": "2026-02-01", "refunded_on": "2026-02-11"
  }
}
```

示例两期本金为 40000.00、60000.00 元，保证金按期缴退，无预警。

## 字段约束

UTF-8 JSON 对象可带 BOM。除顶层 policy 和其中各键外，示例中的键全部必填。拒绝未知键、重复键、非有限数及指数记法。数值用普通十进制数字或字符串，整数部分最多 16 位，负零按零处理。布尔字段只接受 true 或 false。

- price 为合同价（元），大于零且不超过 1000000000000000，deposited 为实缴额，可为零，同一上限，均最多两位小数。
- signed_on 签约日，as_of 核算日，delivery_due 交付截止日，delivered_on 实际交付日。fault、ip_encumbered 分别为人工确认的过错赔偿、知识产权负担标记。
- 日期为 YYYY-MM-DD，均不得早于签约日。实际事件可用 null 表示未发生，非空时不得晚于核算日。约定日期和质保期满日可晚于核算日。推算期限须在公历 0001 至 9999 年内。
- milestones 为 1 至 1000 个对象。id 是区分大小写的唯一编号，限 1 至 40 个英文字母、数字、下划线或连字符。pct 是大于 0 且不超过 100 的百分数，最多两位小数。due_on 为约定付款日，paid_on 为实际全额支付日。invoice_required、acceptance_required 表示是否要求发票、验收，invoice_on、acceptance_on 为相应实际完成日。
- bond 中 submitted_on 为实际提交日，有提交日时 deposited 必须为正，无提交日必须为零。warranty_end 为质保期满日，refunded_on 为实际全额退还日，须已有提交记录且退还不早于提交。
- policy 各百分数为 0 至 100，最多八位小数，0.05 表示 0.05%。天数为 0 至 3650 的整数。下表为拟议默认值。

|参数|默认|用途|
|---|---:|---|
|delay_daily_pct|0.05|交付日违约金率|
|fault_pct|15|过错赔偿率|
|ip_pct|10|知识产权负担违约金率|
|cap_pct|20|累计封顶比例|
|lpr_daily_pct|0.01|买方计息用日百分率，示例值，需自行核定|
|bond_pct|10|保证金比例|
|delivery_limit|30|交付逾期解除权复核天数|
|payment_limit|30|付款逾期解除权复核天数|
|submit_workdays|15|签约后提交工作日数|
|refund_days|10|质保期满后退还自然日数|

## 核算与边界

金额按 Decimal ROUND_HALF_UP 到分。逾期从截止日次日算到实际完成日，未完成算到核算日，最少零天。历史逾期即使已结清也保留。交付日罚按合同价乘日百分率再乘逾期天数，过错、知识产权按标记分别乘合同价，三项各自取整后合计，与按合同价计算的上限取小。百分数均先除以 100。

按输入顺序以合同价乘累计比例取整，再减上期累计金额得本期本金。付款有效到期日取约定日和所有必需凭证完成日的最晚日。已付款按付款当日检查，未付款按核算日检查。缺件时有效日为空，逾期天数和利息暂记零。零本金不计逾期。各期按本金乘日利率乘逾期自然日单利计息，取整后汇总，独立于违约金上限。

|检查|小于|等于|大于|
|---|---|---|---|
|交付或付款逾期天数与对应阈值|正数 WARNING|正数 WARNING|CRITICAL 复核解除权|
|分期比例与 100.00%|CRITICAL|通过|CRITICAL|
|违约金合计与上限|保留原额|保留原额|CRITICAL 并封顶|
|已提交金额与应缴额|CRITICAL|通过|CRITICAL|
|提交或退还日与截止日|按期|按期|CRITICAL|

过错或知识产权标记为真各触发 CRITICAL。未付缺件为 WARNING，已付缺件为 CRITICAL。比例冲突时分期结果仅供排查。保证金应缴为合同价乘保证金比例。签约次日起只计周一至周五，不处理节假日和调休，质保期满次日起计自然日，零天均取起始日。无应缴额不检查提交逾期，无实缴不检查退还逾期。未缴或未退按核算日比较。质保期满前退还为 WARNING。未退本金按实缴额，无息。仅支持一次缴退及每期一次全额付款，不推断合同效力、责任归属、分段利率或部分清偿。

## JSON 输出

数值均为定点字符串，金额及 payment_pct、分期 pct 固定两位小数。日期格式同输入，未发生的实际日期为 null，termination 为布尔值。Markdown 按风险、交付、付款、保证金分节。

- 顶层 policy 为拟议标签，disclaimer 为辅助筛查声明，parameters 为补齐默认值的上述十个参数。price、signed_on、as_of 同输入。payment_pct 为分期比例合计，interest_total 为买方利息合计。
- penalty 含 overdue_days 交付逾期天数、termination 解除权复核标记、delay 延期金额、fault 过错金额、ip 知识产权金额、gross 合计、cap 上限、capped 封顶后金额。
- milestones 数组每项含 id、pct、due_on、paid_on，以及 principal 本金、effective_due 有效到期日或 null、missing 缺件数组（invoice、acceptance）、overdue_days 付款逾期天数、interest 利息、termination 解除权复核标记。
- bond 含 submitted_on、deposited、warranty_end、refunded_on，以及 required 应缴额、submit_due 提交截止日、submit_late_days 提交逾期自然日数、refund_due 退还截止日、refund_late_days 退还逾期自然日数、outstanding 未退本金和 interest 利息（恒为 0.00）。
- alerts 为预警数组，每项含 level（WARNING 或 CRITICAL）、code 规则代码、message 中文说明，无预警时为空数组。

