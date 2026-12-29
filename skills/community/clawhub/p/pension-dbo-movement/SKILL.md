---
name: pension-dbo-movement
display_name: "设定受益计划义务变动复核"
version: "1.0.0"
description: "Discount benefit flows and reconcile DBO movements and funding deficits offline."
description_zh: "按期末期限曲线复算现值，核对义务变动、未解释重新计量和资金缺口。"
---
# 设定受益计划义务变动复核

适用于单个计划、同一币种及单位的期末底稿。仅供底稿辅助复核，须经专业人员复核，不构成最终审计或精算结论。
所有复核规则、期限约定和容限均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录运行 Python 3.10+。必须二选一提供 `--demo` 或 `--input PATH`。
`--format json|md` 默认 json，`--strict-exit` 可选。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

演示含超限和警告，严格模式退出 2。以下 UTF-8 文件 input.json 的结果为 OK，现值 1000.00，缺口 200.00，退出 0。

```json
{
  "opening_dbo": 950,
  "service_cost": 45,
  "interest_cost": 30,
  "benefits_paid": 40,
  "amendments": 5,
  "known_remeasurement": 10,
  "closing_dbo": 1000,
  "closing_assets": 800,
  "reported_deficit": 200,
  "tolerance": "0.01",
  "curve": [{"years": 1, "rate_pct": 3}, {"years": 2, "rate_pct": 4}],
  "cash_flows": [
    {"id": "A", "years": 1, "amount": 412},
    {"id": "B", "years": 2, "amount": "648.96"}
  ]
}
```

## 输入约定

根对象及子对象均拒绝重复键、多余字段。除标注可选外均必填。字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（含转义后解码出的字符）。
数字可用 JSON 数或普通十进制字符串，允许前导负号，整数部分 1–24 位，小数部分如有须为 1–12 位，限 ASCII 数字。
拒绝布尔、科学计数法（含 JSON 数和数字字符串）、非有限数及数字字符串中的空白。金额须为分的整数倍，默认非负。

|字段|含义|
|---|---|
|opening_dbo / closing_dbo|期初 / 账面期末义务|
|service_cost / interest_cost|服务成本 / 已计算的利息成本（利息可负）|
|benefits_paid / amendments|已付福利正向录入后扣减 / 计划修改的有符号影响|
|known_remeasurement|已解释重新计量，可负，可选默认 0，增加义务为正|
|closing_assets / reported_deficit|期末计划资产 / 列报缺口，盈余用负数|
|tolerance|三项差额共用的金额容限，可选默认 0，拟议 / PENDING_POLICY_PARAM|
|curve|1–150 个 {years, rate_pct}，期限严格递增，年有效即期利率按百分数输入，支持 -10 至 100，3 表示 3%|
|cash_flows|1–10000 个 {id, years, amount}，按期限非递减排列，amount 为期末以后预计支付额|

years 为距期末 1–150 的整年数，可写 2.00。id 为区分大小写的唯一字符串，限 1–64 个 ASCII 字母、数字、下划线、连字符或基本汉字（U+4E00–U+9FFF）。
每笔须有同期限曲线点，不插值、不外推。技术范围以外请另行复核。

## 输出与规则

JSON 顶层含 title（标题）、policy（拟议标识）、disclaimer（免责声明）、tolerance、status、cash_flows、summary、alerts。
金额均为两位小数字符串，负零归零。Markdown 按差异、变动和折现明细展示，编号用行内代码保留原样。

- cash_flows 保留输入顺序，每行含 id、years（整数）、amount、rate_pct（十进制字符串）和 pv。
  逐笔现值为 `amount / (1 + rate_pct / 100) ** years`。合计先按期限汇总支付额，再将各期限的折现值精确通分相加。同年付款顺序不影响合计、差额或状态。
  Decimal 基础精度 96 位，折现时按曲线各点年数之和每年增加 15 位，保证分子、分母精确。明细和合计分别按精确商的小数第三位用 ROUND_HALF_UP 舍入到分，合计不累加已舍入的明细。
- summary 含全部输入金额字段（tolerance 单列，含默认的 known_remeasurement）及下表计算字段。
- alerts 为非零差额数组，每项含 field（下表差额字段名）、difference（带方向金额）、severity（WARN 或 CRITICAL）。

|计算字段|公式|
|---|---|
|before_remeasurement|opening_dbo + service_cost + interest_cost − benefits_paid + amendments，负值拒绝|
|unexplained|closing_dbo − before_remeasurement − known_remeasurement|
|present_value|折现合计|
|pv_gap|present_value − closing_dbo|
|calculated_deficit|closing_dbo − closing_assets|
|deficit_gap|calculated_deficit − reported_deficit|

|unexplained、pv_gap、deficit_gap 分别取绝对值|处理|
|---|---|
|为 0|无提示|
|大于 0 且小于容限|WARN|
|等于正容限|WARN|
|大于容限|CRITICAL|

status 取最高级别，无提示为 OK。有效输入默认退出 0，严格模式仅 CRITICAL 退出 2。参数或输入无效退出 1。
未解释差额仅供追查，不能自动判定精算损益原因。工具不推导人口假设、利息或资产上限调整，不验证输入来源。

## 资源索引

- `engine.py` 离线命令行引擎和内置演示
- `test_engine.py` 标准库回归测试
