---
name: meter-ct-rollover
display_name: "互感倍率与电表翻转核量"
version: "1.0.0"
description: "Reconcile a meter bill using declared wraps and timestamped CT/PT ratios. Flag interval energy jumps."
description_zh: "按申报圈数展开表计读数，依实读边界切换互感倍率，定位电量跳变并核对账单。"
---
# 互感倍率与电表翻转核量

仅作辅助核量工具，不构成最终审计或结算结论。适用于单表、单账期、固定模数的正向累计寄存器。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。以下 JSON 可保存为 UTF-8 的 input.json。

```json
{
  "modulus": 1000,
  "readings": [
    {"id":"R1","at":"2026-02-01T00:00:00","value":998},
    {"id":"R2","at":"2026-02-02T00:00:00","value":1,"wraps":1},
    {"id":"R3","at":"2026-02-03T00:00:00","value":5,"wraps":0}
  ],
  "ratios": [
    {"at":"2026-02-01T00:00:00","ct":10,"pt":2},
    {"at":"2026-02-02T00:00:00","ct":20,"pt":2}
  ],
  "billed_kwh":"220.00",
  "tolerance_kwh":"0.01",
  "jump_kwh":160
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例两段分别为 60.000、160.000 kWh，合计 220.000，差额 0.000，无告警。内置演示另含跳变和账单冲突。

必须二选一指定 `--demo` 或 `--input <path.json>`。`--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 后含 CRITICAL 退出 2，仅 WARNING 或无告警退出 0。
参数错误或输入无效退出 1，错误写入标准错误流。`-h` 或 `--help` 查看帮助。

## JSON 输入

仅接受下表字段，禁止重复键。数值可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，可带 1 至 12 位小数。
只用 ASCII 数字和小数点，允许负零并归零。拒绝布尔值、指数、非有限值、空白及控制字符。

|字段|约束|
|---|---|
|modulus|正数，表计回零模数|
|readings|2 至 100000 个对象，每项必填 id、at、value。首项禁止 wraps，其后每项必填 wraps|
|readings[].id|唯一、区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|readings[].value|倍率折算前读数，0 ≤ value < modulus|
|readings[].wraps|上一读数到本读数的申报翻转圈数，非负整数，可写 1.00|
|ratios|1 至 100000 个对象，每项必填 at、ct、pt。ct 与 pt 均为正数倍率|
|两数组的 at|同一时间基准的有效 YYYY-MM-DDTHH:MM:SS 字符串，各数组严格递增。首个倍率与首读同刻，后续变更须与内部读数同刻，末读不能作为生效点|
|billed_kwh|全账期账单电量，非负|
|tolerance_kwh|可选，非负账单容差，默认 0.001 kWh，拟议 / PENDING_POLICY_PARAM|
|jump_kwh|可选，正数区间电量阈值，默认 1000 kWh，拟议 / PENDING_POLICY_PARAM|

## 核量与边界

每对相邻读数构成一个区间，增量 = 止读 − 起读 + 圈数 × 模数。区间电量 = 增量 × 起点生效的 CT × PT。
倍率持续有效至下一变更点。按原值累计、比较，计算所得电量和差额用 ROUND_HALF_UP 独立保留三位小数，分段显示值相加可能与合计有尾差。

|检查量|小于边界|等于边界|大于边界|
|---|---|---|---|
|增量与零|拒绝|允许|允许|
|区间电量与 jump_kwh|正常|正常|WARNING / JUMP|
|核量减账单的绝对值与 tolerance_kwh|通过|通过|CRITICAL / BILL_CONFLICT|

不猜测圈数，不插值补读，不处理换表、复位或反向电量。跳变按区间总电量判断，未按时长折算，需人工结合抄表间隔和原始记录复核。

## JSON 输出

所有数值均为十进制字符串。原始量及增量去除无意义尾零，圈数输出整数文本。

- 根对象含 title、disclaimer、policy（两项阈值均标为拟议 / PENDING_POLICY_PARAM）、modulus、tolerance_kwh、jump_kwh、intervals、total_kwh（合计）、billed_kwh、difference_kwh（合计减账单）、alerts。
- intervals 按时间排列，每项含 start、end（时间），start_id、end_id（读数标识），before、after（起止读数），wraps、delta（展开增量）、ct、pt、energy_kwh、jump（是否跳变，布尔值）。
- alerts 为对象数组，每项含 level、code（组合见边界表）、message（中文提示，跳变附起止标识）。无告警返回空数组。

## 资源索引

- `engine.py` 提供命令行、分段计算和报告。
- `test_engine.py` 覆盖核量边界、文档示例和命令行退出码。
