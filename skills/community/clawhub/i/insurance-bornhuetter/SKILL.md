---
name: insurance-bornhuetter
display_name: "未决赔款先验融合准备金"
version: "1.0.0"
description: "Estimate cohort IBNR and reconcile unpaid losses using externally supplied reporting fractions."
description_zh: "按分组融合先验赔款与已报赔款，计算未决准备金并核对隐含终值。"
---
# 未决赔款先验融合准备金

适用于已有同一估值日、同一口径的分组赔款和外部报告进度时的准备金复核。
仅供辅助测算，不构成最终审计结论或准备金确认意见。所有未确认限额均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+，仅需标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使 CRITICAL 返回 2，其他有效报告返回 0。未启用时有效报告均返回 0。
参数或输入无效返回 1，错误写入标准错误流。用 `-h` 或 `--help` 查看帮助。
演示中 B 组未决 312000.00 元，超过拟议限额 300000.00 元，前两条命令分别返回 2 和 0。

第三条命令的 input.json 如下，返回 0。

```json
{
  "cohorts": [
    {
      "id": "A",
      "earned_premium": "100000",
      "expected_loss_ratio": "0.65",
      "reported_fraction": 0.6,
      "reported_losses": 40000,
      "paid_losses": 25000,
      "unpaid_limit": 41000
    }
  ]
}
```

先验终值 65000.00 元，未报比例 0.4，IBNR 26000.00 元，已报未付 15000.00 元。
未决合计 41000.00 元，恰等于限额。隐含终值 66000.00 元，核对差额 0.00 元，无告警。
只将限额改为 40999.99 元时，A 组超限 0.01 元，第三条命令返回 2。

## 输入与边界

UTF-8 JSON（可带 BOM）对象仅含非空数组 `cohorts`。禁止重复键及额外字段。
每组字段如下，除限额外均必填。金额以元计，须为非负整分，允许多余的尾零。
数值可用普通十进制 JSON 数或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的完整字符串。
两种形式都禁止科学计数法（e/E）和非有限数。拒绝布尔值、百分号和数字字符串内的空白。
负零归零。比例用小数表示。

|字段|含义与规则|
|---|---|
|id|唯一非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、行或段分隔符和孤立代理码点|
|earned_premium|已赚保费，可为零|
|expected_loss_ratio|预期赔付率，非负，可大于 1|
|reported_fraction|外部已报告比例，低于 0 或高于 1 拒绝，等于 0 时全额计入先验，等于 1 时 IBNR 为零|
|reported_losses|累计已报赔款，含已付部分|
|paid_losses|累计已付赔款，小于已报时保留差额，等于时已报未付为零，大于时拒绝整份输入|
|unpaid_limit|可选分组未决限额，拟议 / PENDING_POLICY_PARAM。省略则不检查，未决小于或等于限额无告警，大于时触发 CRITICAL|

### 数值范围

计算在局部 Decimal 上下文中进行，指数边界 `Emin` 和 `Emax` 分别设为当前 Python
的 `decimal.MIN_EMIN` 和 `decimal.MAX_EMAX`。默认指数上限 999999 不再限制计算。
例如在上例中，将已赚保费改为由 1 后接 1,000,000 个零组成的字符串，并将两个比例都改为 1，
则先验终值等于已赚保费，IBNR 为 0.00 元，未决合计为 15000.00 元，严格模式返回 0。

计算精度从 50 位起，逐组取当前精度与本组所需位数的较大值。本组所需位数为各字段值的
字符数之和（含 id，JSON 数按定点格式计，字符串按原文计），再加分组总数的十进制位数和 10 位余量。
所需位数超过 `decimal.MAX_PREC` 或运算超出 Decimal 可表示范围时返回 1。超长输入和完整定点输出还受可用内存限制。

## JSON 输出与计算

顶层字段为 `policy`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助声明）、
`cohorts`（原顺序）、`totals`（金额合计）和 `alerts`（告警数组）。
各组返回全部输入字段，缺省限额输出 null。金额为两位小数字符串，比例为去尾零的定点字符串。
新增字段如下。

|字段|公式|
|---|---|
|prior_ultimate|已赚保费 × 预期赔付率|
|unreported_fraction|1 − 已报告比例|
|ibnr|未舍入先验终值 × 未报比例|
|reported_unpaid|已报 − 已付|
|total_unpaid|已报未付 + IBNR|
|implied_ultimate|已报 + IBNR|
|difference|隐含终值 − (已付 + 未决合计)，应为零|

先验列示值和 IBNR 分别按 Decimal ROUND_HALF_UP 舍入到分，后续加减采用已舍入 IBNR。
`totals` 逐列加总分组的 earned_premium、reported_losses、paid_losses 及表内除 unreported_fraction 外的六个金额字段。
每条告警含 `id`、`level`（CRITICAL）、`code`（UNPAID_LIMIT）、`message`（未决合计超过拟议限额），无告警为空数组。
限额不截断结果。工具不推断报告比例，不验证外部假设的适用性，不做折现或风险调整。

## 资源索引

- `engine.py` 提供命令行、计算、示例和中文报告。
- `test_engine.py` 覆盖公式、边界、输入校验、文档示例和退出码。
