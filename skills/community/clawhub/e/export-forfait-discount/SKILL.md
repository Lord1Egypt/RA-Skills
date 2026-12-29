---
name: export-forfait-discount
display_name: "出口福费廷票据包净收款"
version: "1.0.0"
description: "Discount export notes using simple annual yields and reconcile net proceeds with dealer cash."
description_zh: "按逐票年单利率和含宽限期的天数折现，扣除整包固定费用，核对交易商报价。"
---
# 出口福费廷票据包净收款

适用于同币种票据包报价复核。仅为辅助测算工具，须人工复核，不构成最终审计结论。
报价差异提示阈值 0.00（拟议 / PENDING_POLICY_PARAM）。不推断合同条款、节假日、汇率或其他费用。

## 使用示例

在技能目录中使用 Python 3.10+。以下为 `input.json` 的完整内容。

```json
{
  "notes": [
    {"note_id":"A-01","face":"102000.00","maturity_days":175,"grace_days":5,"yield_rate":"0.04"},
    {"note_id":"B-02","face":50500,"maturity_days":87,"grace_days":3,"yield_rate":0.04}
  ],
  "fixed_fees":"250.00",
  "dealer_cash":"149700.00"
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例两票现值为 100000.00、50000.00，合计 150000.00，净收款 149750.00，报价差额 -50.00，产生 WARNING，退出 0。
内置演示追加重复票号，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
输入或参数无效时向标准错误输出错误并退出 1。有效报告默认退出 0，启用 `--strict-exit` 后有 CRITICAL 退出 2，其余退出 0。

## JSON 输入

UTF-8 对象，示例中所有字段必填，拒绝额外字段和重复键。
数值可用 JSON 数字或十进制字符串，格式为 `-?[0-9]{1,24}(\.[0-9]{1,12})?`，JSON 数字另须符合 JSON 语法。
拒绝布尔值、指数、非有限值和空白。负零归零。以下长度与位数限制为技术输入约束。

|字段|含义与约束|
|---|---|
|notes|1 至 1000 个票据对象，按输入顺序处理|
|notes[].note_id|1 至 64 个可打印字符的字符串，首尾无空白，精确区分大小写|
|notes[].face|正票面金额|
|notes[].maturity_days、notes[].grace_days|非负整数天，分别为剩余到期天数和宽限天数|
|notes[].yield_rate|有符号年单利率，0.04 表示 4%，允许负收益率|
|fixed_fees|整包固定费用合计，非负，仅扣一次|
|dealer_cash|交易商净现金报价，非负|

所有金额输入须为 0.01 的整数倍，使用同一货币主单位。

## 规则与边界

延长天数 = 到期天数 + 宽限天数。除数 = 1 + 年单利率 × 延长天数 / 360。
逐票现值 = 票面 / 除数。以 Decimal 分式精确求和，净收款 = 未舍入现值合计 − 固定费用。
金额各自按 ROUND_HALF_UP 保留两位，明细显示值之和可能与合计有分差。允许费用超过现值，净收款显示为负。

|条件|处理|
|---|---|
|票号重复|从第二次出现起报 CRITICAL / DUPLICATE_NOTE|
|除数 < 0 或 = 0|CRITICAL / INVALID_DIVISOR，该票 pv 为 null|
|除数 > 0|计算该票现值，即使票号重复也保留明细|
|报价减已舍入净收款 < 0 或 > 0|WARNING / CASH_DIFFERENCE，分别提示偏低或偏高|
|差额 = 0|无报价预警|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议阈值和复核声明字符串。
- `notes` 为逐票数组。每行含 `note_id`、`face`、`maturity_days`、`grace_days`、`extended_days`（延长天数）、`yield_rate`、`pv`（现值）。天数为 JSON 整数，利率为普通十进制字符串。
- `fixed_fees`、`dealer_cash` 回显输入。`total_pv`、`net_cash`、`dealer_minus_net` 依次为现值合计、净收款、报价减净收款。有 CRITICAL 时后三项均为 null，暂停报价比较。非空金额均为两位小数字符串。
- `alerts` 为预警数组，每项包含字符串 `level`、`code`、`message`，等级与代码见上表，无预警时为空数组。

## 资源索引

- `engine.py` 负责校验、折现、对账和报告。
- `test_engine.py` 提供标准库单元测试、文档示例与命令行回归测试。
