---
name: accrual-effective-fee
display_name: "贷款发放费用实际利率摊销"
version: "1.0.0"
description: "Roll forward loan carrying amounts using supplied effective period rates and reconcile maturity balances."
description_zh: "根据已给定的期间实际利率、现金票息及回收本金测算递延费用摊销，核对到期余额。"
---
# 贷款发放费用实际利率摊销

适用于单笔贷款发放费用摊销、分期收本复核及到期对账。仅供辅助测算，不作为最终审计结论或入账依据。

## 使用示例

在仓库根目录执行。将下方示例保存为 `loan.json` 即可使用文件模式。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input loan.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
正常输出返回 0。指定 `--strict-exit` 后任一 CRITICAL 返回 2，只有 WARNING 或无提示返回 0。
参数、文件或数据错误写入标准错误并返回 1。`-h` 或 `--help` 显示帮助。
演示数据到期余额为 -245.90 元，故第一条命令返回 2。

```json
{
  "principal": "1000.00",
  "deferred_fee": 10,
  "tolerance": "0.00",
  "periods": [
    {"date":"2026-06-30","rate":"0.02","coupon":"14.80","principal_receipt":400},
    {"date":"2026-12-31","rate":0.02,"coupon":"6.90","principal_receipt":600}
  ]
}
```

示例初始账面价值 990.00 元，两期实际利息分别为 19.80、11.90 元，各摊销 5.00 元。
第一期期末账面价值 595.00 元，到期本金和账面余额均为 0.00 元，无预警。

## JSON 输入

UTF-8 对象，可带 BOM。除 tolerance 外全部必填，拒绝重复键及额外字段。

|字段|含义与约束|
|---|---|
|principal|发放本金，须大于 deferred_fee|
|deferred_fee|非负递延净费用|
|tolerance|到期账面余额绝对值容差，默认 0 元，默认值及自定义值均为拟议 / PENDING_POLICY_PARAM|
|periods|非空对象数组，最后一条视作到期|
|periods[].date|唯一期间标识，YYYY-MM-DD 有效日期字符串，严格递增|
|periods[].rate|已给定的期间实际利率，小数形式，0.02 表示 2%，最多 12 位小数|
|periods[].coupon|本期现金票息|
|periods[].principal_receipt|本期回收本金，不超过期初剩余本金|

数值可用 JSON 数或普通十进制字符串，均非负，整数部分最多 24 位有效数字，金额单位元且最多两位小数。
字符串只接受可选负号、ASCII 数字和可选小数部分，负零按零处理。拒绝布尔、非有限值、指数、空白和控制字符。

## 计算与边界

初始账面价值 = 本金 − 递延净费用。每期实际利息 = 期初账面价值 × 期间利率，使用 Decimal 和 ROUND_HALF_UP 舍入到分。
费用摊销 = 实际利息 − 票息，可为负。期末账面价值 = 期初账面价值 + 费用摊销 − 回收本金，作为下期期初。
剩余本金仅扣减回收本金。保留带符号尾差，不自动冲平。

|判定|结果|
|---|---|
|初始账面价值 ≤ 0 或累计回收本金 > 本金|输入无效|
|到期剩余本金 > 0|CRITICAL / PRINCIPAL_OUTSTANDING，独立于容差|
|到期账面余额 = 0|无余额提示|
|0 < 到期账面余额绝对值 ≤ 容差|WARNING / MATURITY_RESIDUE|
|到期账面余额绝对值 > 容差|CRITICAL / MATURITY_RESIDUE|

不反求利率、不按日期折算年利率、不判断合同适用性。仅核对到期状态，期间账面价值按公式连续滚动。

## JSON 输出

顶层对象中所有金额为固定两位小数字符串，利率为去尾零的十进制字符串。

- `policy` 为“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助测算声明。
- `principal`、`deferred_fee`、`tolerance` 为采用值，`initial_basis` 为初始账面价值。
- `schedule` 为逐期对象数组。每行含 `date`、`opening`（期初账面价值）、`rate`、`interest`（实际利息）、`coupon`、`amortization`（费用摊销）、`principal_receipt`、`closing`（期末账面价值）、`principal_remaining`（期末剩余本金）。
- `total_amortization` 为累计费用摊销，`principal_remaining` 为到期剩余本金，`maturity_residue` 为到期账面余额。
- `alerts` 为提示对象数组，无提示时为空。每项含字符串 `level`、`code`（见边界表）及 `message`（中文说明）。

## 资源索引

- `engine.py` 提供命令行、演示和报表。
- `test_engine.py` 提供标准库单元测试及命令行验证。
