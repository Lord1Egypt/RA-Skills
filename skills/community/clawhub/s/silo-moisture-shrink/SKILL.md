---
name: silo-moisture-shrink
display_name: "粮仓水分折耗与烘干结算"
version: "1.0.0"
description: "Reconcile grain tickets, moisture shrink, handling loss and drying electricity costs offline."
description_zh: "按交粮票核算干物质、除水量、搬运损耗及烘干电费，复核应付重量差异。"
---
# 粮仓水分折耗与烘干结算

适用于同一结算口径下的入仓票据复核。所有结算规则、参数及阈值均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须经专业人员复核，不构成最终审计或结算依据。

## 使用示例

在仓库根目录使用 Python 3.10+。输入源二选一，`--format` 可选 json（默认）或 md。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input intake.json --format json --strict-exit
```

演示含三个级别，首条命令返回 2。以下为 intake.json 的完整示例。

```json
{
  "target_pct": 10,
  "handling_pct": "1",
  "kwh_per_kg_water": "0.8",
  "yuan_per_kwh": 0.65,
  "tolerance_kg": 1,
  "tickets": [
    {"id": "T-A", "wet_kg": 9000, "measured_pct": 20, "ticket_payable_kg": 7920}
  ]
}
```

示例干物质 7200 千克，除水 1000 千克，搬运损耗 80 千克，应付 7920 千克，
差额 0，耗电 800 千瓦时，电费 520 元，结果 OK，返回 0。

## 输入约定

UTF-8 JSON（可带 BOM），各层字段均必填，禁止重复或额外字段。
字段名和字符串值不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的字符。
数值接受非负普通十进制 JSON 数或字符串，整数部分最多 16 位，小数最多 6 位，
千克字段最多 3 位，零值统一为 0。禁止布尔值、指数、非有限值和字符串内空白。
百分数按百分数值输入，范围 [0, 100)。

|根字段|含义|
|---|---|
|target_pct|目标湿基水分 %|
|handling_pct|烘后搬运损耗率 %|
|kwh_per_kg_water|每千克除水耗电量（千瓦时）|
|yuan_per_kwh|电价（元/千瓦时）|
|tolerance_kg|单票绝对差额容差（千克）|
|tickets|1 至 1000 个票据对象，按输入顺序处理|

|票据字段|含义|
|---|---|
|id|脱敏唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线，首字符为字母或数字|
|wet_kg|入仓净湿重，须大于 0|
|measured_pct|实测湿基水分 %|
|ticket_payable_kg|票面列明的折后应付重，不得超过湿重|

## 计算与输出

JSON 根对象含 `title`、`policy_status`、`disclaimer`（标题、拟议标记、声明），
`parameters`（输入的五个数值参数）、`level`（最高级别）、
`counts`（OK、WARN、CRITICAL 三个整数计数）、`tickets`（明细数组）和 `totals`（合计对象）。
明细含 `id`、`measured_pct`、`level` 及下表全部字段。合计仅含下表字段，逐票相加。
计数以外的业务数值输出为普通十进制字符串，去掉小数末尾的零。

Markdown 的折耗对账表和烘干电费表按输入顺序列票，票号均用行内代码显示。
例如 `A-X`、`A-_X_`、`A-__X__` 渲染后保留各自的下划线，复制得到的票号与 JSON 的 `id` 一致。

设湿重 W、实测水分 M、目标水分 T。Decimal 精度 80，逐步按 ROUND_HALF_UP
将重量舍入至 0.001 千克、电量至 0.000001 千瓦时、费用至 0.01 元。

|明细及合计字段|逐票口径|
|---|---|
|wet_kg|W|
|dry_matter_kg|入仓干物质 W × (100 − M) / 100，仅展示与汇总|
|water_removed_kg|M ≤ T 时为 0，不补重。M > T 时为 W × (M − T) / (100 − T)|
|after_drying_kg|W 减已舍入除水量|
|handling_loss_kg|烘后重 × handling_pct / 100|
|payable_kg|烘后重减已舍入搬运损耗|
|ticket_payable_kg|原票面应付重|
|difference_kg|票面应付重减计算应付重，正数表示票面偏高|
|energy_kwh|已舍入除水量 × kwh_per_kg_water|
|drying_cost_yuan|已舍入电量 × yuan_per_kwh|

|单票差额绝对值|级别|仅该级别时 --strict-exit|
|---|---|---|
|0（含容差为 0）|OK|0|
|大于 0 且小于或等于容差|WARN|0|
|超过容差|CRITICAL|2|

正负差额不抵销级别。未启用严格模式时有效输入均返回 0。参数或输入错误返回 1，错误写入 stderr。
仅估算烘干电费，不包含燃料、税费或粮款，也不验证票据真伪和仪器精度。

## 资源索引

- `engine.py` 离线 CLI、脱敏演示及中文报告
- `test_engine.py` 标准库 unittest 边界及命令行测试
