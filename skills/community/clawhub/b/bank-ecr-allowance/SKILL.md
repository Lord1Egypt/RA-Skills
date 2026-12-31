---
name: bank-ecr-allowance
display_name: "银行账户服务费抵扣核算"
version: "1.0.0"
description: "Calculate earnings credit from daily balances and reconcile eligible fee offsets for one period."
description_zh: "按正余额积数、准备金比例与年抵扣率核算可用额度，区分费用类别并复核账单抵扣及到期额度。"
---
# 银行账户服务费抵扣核算

适用于单账户、单币种、单结算期的 ECR 账单复核。仅作辅助核算，不构成最终审计结论，请按账户协议及账单复核。
费率、准备金、计日基数、分类、到期及告警口径均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。

```console
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input period.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
输入无效时写入标准错误并返回 1。有效输入默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无告警仍返回 0。
演示计提 27.00，抵扣 20.00，作废 7.00，应付 6.00，账单填报 26.00，严格模式返回 2。

示例 period.json（UTF-8，可带 BOM）

```json
{
  "daily_balances": [
    {"date": "2026-02-01", "balance": "100000.00"},
    {"date": "2026-02-02", "balance": -50}
  ],
  "reserve_fraction": "0.1",
  "annual_credit_rate": 0.036,
  "day_basis": 360,
  "fees": [
    {"id": "A", "fee_class": "eligible", "amount": 12},
    {"id": "B", "fee_class": "ineligible", "amount": 4}
  ],
  "claimed_offset": "9.00"
}
```

示例可计提积数 90000，计提和抵扣均为 9.00，作废 0.00，应付 7.00，无告警。

## 输入约定

根对象及各行均拒绝重复键和多余字段。除 claimed_offset 外全部必填。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，可带 1 至 18 位小数，使用半角数字。
拒绝布尔值、空白、正号、指数和非有限数，负零归零。金额使用同一货币单位。

|字段|类型与约束|
|---|---|
|daily_balances|非空数组，每项为 date 和 balance 组成的对象|
|date|真实日历日期字符串 YYYY-MM-DD，严格递增，禁止重复。仅计列出的日期，不补缺日|
|balance|有符号日余额|
|reserve_fraction、annual_credit_rate|各为闭区间 [0,1] 的比例，0.036 表示 3.6%|
|day_basis|数值等于 360、365 或 366|
|fees|数组，可为空，每项含 id、fee_class、amount|
|id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|fee_class|字符串 eligible（可抵扣）或 ineligible（不可抵扣）|
|amount|非负费用|
|claimed_offset|可选，非负账单抵扣额，必须是分的整数倍|

## 规则与边界

全期比例固定。逐日取正余额，汇总乘以准备金比例得到准备金积数。正余额积数减准备金积数得到可计提积数。
计提额度 C = 可计提积数 × 年抵扣率 ÷ 计日基数。设可抵扣费用合计为 F，不可抵扣费用合计为 N。

|条件|核算抵扣|到期作废|应付费用|
|---|---:|---:|---:|
|C < F|C|0|F − C + N|
|C = F|F|0|N|
|C > F|F|C − F|N|

余额小于或等于零时贡献为零。准备金比例为 1 或年抵扣率为 0 时无额度。
金额按未舍入值分别计算，输出时以 ROUND_HALF_UP 保留两位，分项显示值相加可能有分位差异。
不推断费用类别、缺失日期或协议条款，不处理跨期结转、分段费率或多币种换算。

## JSON 输出

|字段|类型与含义|
|---|---|
|skill_id、policy、disclaimer|字符串，技能标识 567_bank_ecr_allowance、拟议标记、辅助核算声明|
|day_count、day_basis|整数，列入天数及年计日基数|
|reserve_fraction、annual_credit_rate|十进制字符串，准备金比例和年抵扣率|
|positive_balance_days、reserve_balance_days、eligible_balance_days|十进制字符串，正余额、准备金、可计提积数|
|earned_credit、eligible_fees、ineligible_fees|两位金额字符串，计提额度及两类费用合计|
|offset、expired_credit、payable|两位金额字符串，核算抵扣、到期作废、应付费用|
|claimed_offset|两位金额字符串，未提供时为 null|
|alerts|数组，每项含字符串 level、code、message，无告警为空数组|

账单抵扣低于或高于按分输出的核算抵扣触发 CRITICAL / OFFSET_CONFLICT，相等或未提供时不触发。
按分输出的到期额度大于零触发 WARNING / EXPIRED_CREDIT。账单填报不改变核算结果。

## 资源索引

- `engine.py` 提供命令行、输入校验、计算及中文报告。
- `test_engine.py` 覆盖数值边界、账单核对、文档示例及命令行行为。
