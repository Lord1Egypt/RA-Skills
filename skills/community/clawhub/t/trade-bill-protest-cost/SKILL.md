---
name: trade-bill-protest-cost
display_name: "票据追索链垫款核算"
version: "1.0.0"
description: "Calculate simple interest and documented expenses along a dishonored bill settlement chain."
description_zh: "按未付票面额和历次实付额逐段核算单利、凭证费用与追索额，提示日期倒序和费用复用。"
---
# 票据追索链垫款核算

适用于拒付后多次清偿的对账和费用复核。仅作辅助核算，不构成最终审计结论或法律意见。
年利率、年基数和费用判定口径均为**拟议 / PENDING_POLICY_PARAM**，须另行确认。
不核验凭证真实性、持票资格、追索期限或法定利率，不推断未付差额的后续归属。

## 使用示例

在仓库根目录执行，示例输入可另存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`，`--input -` 从标准输入读取。
输入编码为 UTF-8，可带 BOM。`--format json|md` 默认 md。支持 `-h`、`--help`。
有效报告默认退出 0。开启 `--strict-exit` 后含 CRITICAL 退出 2，干净或仅 WARNING 退出 0。
演示包含两类严重冲突及警告。输入或参数错误向标准错误输出诊断，退出 1。

```json
{
  "unpaid_face": "10000.00",
  "dishonor_date": "2026-01-01",
  "basis": 365,
  "settlements": [
    {
      "id": "A", "date": "2026-01-11", "rate_pct": "3.65", "paid": "9900",
      "expenses": [
        {"id": "C1", "amount": "5", "documented": true, "eligible": true}
      ]
    },
    {
      "id": "B", "date": "2026-01-21", "rate_pct": "3.65", "paid": "9909.90",
      "expenses": []
    }
  ]
}
```

示例无告警。首段追索额 10015.00 元，次段按实付 9900.00 元计息 9.90 元，追索额及下段本金均为 9909.90 元。

## 输入约定

各层字段均必填，拒绝多余字段、重复键。数值可用 JSON 数字或对应十进制字符串，
整数部分至多 30 位，无多余前导零，小数部分至多 12 位。禁止指数、布尔数值、非有限数和空白。
日期为有效公历 YYYY-MM-DD。ID 为 1 至 64 个 ASCII 字母、数字、下划线、短横线或汉字（U+4E00 至 U+9FFF），区分大小写。

|层级|字段和类型|
|---|---|
|根对象|unpaid_face 正数，拒付时未付票面额（元）；dishonor_date 日期；basis 正整数，年计息天数；settlements 非空清偿对象数组|
|清偿|id 唯一字符串；date 日期；rate_pct 非负数，年利率百分数（3.65 表示 3.65%）；paid 实付正数（元）；expenses 费用数组，可空|
|费用|id 全链凭证字符串，与清偿编号分开管理；amount 正数（元）；documented 有凭证、eligible 符合条件，均为布尔值|

## 规则与边界

按输入顺序处理。首段从拒付日按未付票面额计息，之后从上笔有效清偿日按其实付额计息。
单利 = 本金 × 年利率百分数 × 自然日差 ÷ (100 × 年基数)。追索额 = 本金 + 单利 + 本段计入费用。
全程 Decimal，输出金额独立按 ROUND_HALF_UP 保留两位，分项显示之和可能有尾差。

|条件|处理|
|---|---|
|清偿日早于起日|CRITICAL / REVERSED_DATE，校验字段但跳过本笔，不占用新凭证，不改变本金和起日|
|同日或晚于起日|同日零利息，晚于起日按实际日差计息|
|有效段首次出现的费用|仅两标志都为真时计入，否则 WARNING / EXCLUDED_COST，仍登记编号|
|复用已登记编号，包括同段重复|CRITICAL / REUSED_COST，排除该费用，保留其余有效核算|
|实付小于、等于或大于追索额|均按实付原值滚入下一段，不自动补差或限制实付|
|负利率、非正金额、非正或非整数基数、清偿编号重复|输入无效；负零按零判断|

## JSON 输出

- 根对象含 title、policy、disclaimer（字符串），unpaid_face、next_principal（金钱字符串），dishonor_date（日期字符串），basis（整数），rows、alerts（数组）。无有效段时下段本金仍为初始未付额。
- rows 每个有效段含 id、start、date（编号及起止日期字符串），days（整数），rate_pct（普通十进制字符串），cost_ids（计入凭证字符串数组），principal、interest、costs、claim、paid（本金、单利、费用、追索额、实付，均为两位小数字符串，单位元）。
- alerts 每项含 level、code、id、message（级别、代码、清偿编号、说明，均为字符串），无告警为空数组。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示和核算逻辑。
- `test_engine.py` 覆盖边界、异常输入和 CLI 退出码。
