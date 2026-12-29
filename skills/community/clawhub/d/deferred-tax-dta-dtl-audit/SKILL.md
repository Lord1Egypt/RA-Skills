---
name: deferred-tax-dta-dtl-audit
display_name: "企业所得税递延所得税资产/负债（DTA/DTL）暂时性差异、税率重估与减值复算器"
version: "1.0.0"
description: "Recalculate temporary differences, rate changes, loss utilization and the effective tax rate bridge offline."
description_zh: "按已核定的计税基础、转回税率和所得预测复核递延所得税及有效税率调节。"
---
# 企业所得税递延所得税资产/负债（DTA/DTL）暂时性差异、税率重估与减值复算器

仅供财税辅助复核，不构成注册会计师审计签署或最终审计结论。
适用于期末余额、税率变动、亏损可收回性与费用调节复核。无网络依赖，不计算当期研发加计扣除。

## 使用示例

在技能目录下使用 Python 3.10+。将下方 JSON 作为 UTF-8 文件 input.json 提供。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
输入或参数错误返回 1。有效报告默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。
演示含严重风险与警告。以下输入严格模式返回 0。

```json
{
  "standard": "IAS12", "year": 2026,
  "pretax_profit": 10000, "statutory_pct": 25, "reported_tax": 2560,
  "materiality": 0, "adjustments": [{"id":"永久差异","tax":10}],
  "forecast": [{"year":2027,"income":500}],
  "items": [
    {"id":"折旧","kind":"asset","origin":"PL","carrying":3000,"tax_base":2000,"old_pct":15,"enacted_pct":25},
    {"id":"重估","kind":"asset","origin":"OCI","carrying":800,"tax_base":600,"old_pct":15,"enacted_pct":25},
    {"id":"亏损","kind":"nol","origin":"PL","loss":500,"expiry":2027,"recognized":500,"old_pct":15,"enacted_pct":25}
  ]
}
```

复算 DTA 125 元、DTL 300 元、损益费用 50 元、OCI 费用 20 元，ETR 25.6%，未解释税额 0 元。

## JSON 输入

除 materiality 外均必填，拒绝多余或重复字段。数组各至多一万行，仅 items 不可为空。
数字接受普通十进制数或数字字符串（最多 40 字符），两者均拒绝指数写法。拒绝布尔值、非有限数及含空白的数字字符串。
字段名和字符串值均不得含 C0、DEL 或 C1 控制字符，即使使用 JSON 转义也会拒绝。
金额单位为元，绝对值至多 10^24，最多两位小数，除明确可负外须非负。
百分数为 0 至 100，最多六位小数。年份须为 1 至 9999 的整数值，允许小数部分全为零。
id 限 1 至 48 个英文字母、数字、下划线、连字符或基本汉字，各数组内区分大小写且唯一。

|字段|含义|
|---|---|
|standard, year|IAS12、CAS18 或 ASC740，报告年末年份|
|pretax_profit, statutory_pct, reported_tax|税前利润、法定税率、列报损益所得税费用（含当期与递延，不含 OCI），利润和费用可负|
|materiality|未解释税额绝对值上限，默认 0 元，拟议 / PENDING_POLICY_PARAM|
|adjustments[]|每行 id、tax，其他已解释损益税额影响，可负，排除本次自动计算的损益重估|
|forecast[]|每行 year、income，报告年后严格递增，填扣除其他占用后可抵亏的所得，缺年按零|
|items[]|每行 id、kind、origin、old_pct、enacted_pct，加下列分型字段|
|kind 为 asset 或 liability|carrying 账面价值、tax_base 计税基础。使用权资产与租赁负债分别列行|
|kind 为 nol|loss 为正的未用亏损，expiry 为最后可用年（不得早于报告年），recognized 为实际确认所依据的亏损本金，介于 0 与 loss 之间|
|origin|PL 或 OCI，亏损仅限 PL|
|old_pct, enacted_pct|原计量税率及经核定的已颁布转回税率，同项多档税率须按可独立计量的部分拆分|

## 规则与边界

|条件|处理|
|---|---|
|资产账面减税基、负债税基减账面|正为应纳税 DTL，零为 NONE，负为可抵扣 DTA|
|亏损|差异记为负的 loss，单独作为 DTA 来源。按 expiry、id 升序占用同一所得池，先使用最早年度，含到期年。报告年末到期无未来支持|
|确认 DTA 大于可支持税额|逐项 CRITICAL / NOL_OVERSTATEMENT，不跨项抵销|
|确认 DTA 小于或等于可支持税额|若亏损无法全额使用，WARNING / NOL_SHORTFALL，否则无提示|
|未解释绝对额大于上限|CRITICAL / ETR_PLUG|
|非零且小于或等于上限|WARNING / ETR_RESIDUAL，零差额无提示|
|税前利润为零|WARNING / ZERO_PROFIT，继续核对税额，计算税率和百分点为 null|

金额逐行按基数乘百分数除以 100，ROUND_HALF_UP 至分后汇总。原、新净负债均按同一确认基数算 DTL 减确认 DTA。
新减原为重估费用，负数为收益。IAS12 与 CAS18 模式按 origin 分流。
ASC740 模式仅模拟税法税率变化计入持续经营损益的场景，OCI 来源的重估亦进损益。
预期费用为税前利润乘法定税率舍入至分，加其他调整和损益重估。列报减预期为未解释额。
各项税率或百分点按对应税额除以有符号税前利润乘 100，ROUND_HALF_UP 至六位，因舍入展示相加可能有尾差。

## JSON 输出

全部数值为无指数、去尾零的十进制字符串（零利润例外见上表）。

- 顶层 title、disclaimer、policy（拟议 / PENDING_POLICY_PARAM）、standard、year、items、forecast、totals、bridge、alerts。
- items[] 回显对应输入字段，另含 difference、classification、old_net、new_net（原新净负债）、下列汇总同名字段。仅 nol 多出 supported（可用亏损本金）。
- totals 汇总 gross_dta 毛额、allowance 已扣减额、booked_dta 确认额、dtl 负债、required_allowance 所需扣减额、overstatement 高估额、pnl 损益和 oci 其他综合收益重估费用。扣减额分别为毛额减确认额、毛额减可支持税额。
- forecast[] 回显 year、income，增加 remaining 剩余所得。
- bridge 含 pretax_profit、statutory_pct、reported_tax、materiality、adjustments（id、tax），以及 statutory_tax 基准税额、other_tax 其他调整合计、pnl、expected_tax 预期费用、plug 未解释额、other_pp、pnl_pp、plug_pp 对应百分点、expected_pct 预期税率、etr_pct 列报有效税率。
- alerts[] 含 level、code、message，无提示为空数组。

## Markdown 输出

风险提示、暂时性差异表和亏损到期明细中的项目编号均使用行内代码，保留 `A`、`_A_`、`__A__` 等编号的区别。
JSON 中的 id 和预警 message 保留原始编号，不添加反引号。

## 使用限制

仅覆盖同一主体、税区和可互抵的亏损池。非亏损可抵扣差异假定全额确认。预测和税率须由使用者验证。
亏损扣减为可收回性测算，不自动入账或调整 ETR。调节项真实性、确认例外、证据概率、年度抵扣限制、直接计入权益项目和跨期变动须另行复核。
演示税率及金额仅为模拟，不代表实际优惠资格或法定参数。

## 资源索引

- `engine.py` 提供离线 CLI 和脱敏演示。
- `test_engine.py` 提供标准库回归测试。
