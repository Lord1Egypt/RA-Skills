---
name: rail-wagon-pool
display_name: "铁路货车周转保有量核算"
version: "1.0.0"
description: "Calculate steady-state wagon occupancy and fleet needs with maintenance reserve."
description_zh: "按循环发车计划和归还时滞核算逐时段占用、峰值与检修预留后的保有量，提示缺车。"
---
# 铁路货车周转保有量核算

适用于等长时段、周期重复的发车计划。检修预留和保有量比较参数均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成最终审计结论或调度指令。

## 使用示例

从仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。文件为 UTF-8 JSON，可带 BOM，路径 `-` 表示标准输入。
`--format` 可选 json 或 md，默认 md。有效输入默认退出 0，加 `--strict-exit` 后仅 CRITICAL 退出 2。
输入或参数无效退出 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

plan.json 与演示数据相同。

```json
{
  "horizon": 4,
  "reserve": "0.15",
  "fleet": 40,
  "departures": [
    {"id":"A","slot":0,"count":12,"lag":2},
    {"id":"B","slot":1,"count":8,"lag":4},
    {"id":"C","slot":3,"count":10,"lag":6}
  ]
}
```

各时段占用为 [40, 30, 18, 28]，峰值 40 辆，按 0.85 可用比例需 48 辆，缺 8 辆，严格模式退出 2。

## JSON 输入

仅接受下表字段，除 fleet 外均必填。禁止重复键。数值可用 JSON 数字或十进制字符串，
可带负号，整数部分 1 至 60 位，可选小数部分 1 至 30 位，仅 ASCII 数字。
拒绝布尔值、空白、科学计数和非有限值。负零归零，整数允许全零小数部分。

|字段|类型与边界|
|---|---|
|horizon|周期时段数 H，整数 1 至 100000|
|reserve|检修预留比例 r，0 ≤ r < 1|
|fleet|可选，现有总保有量，非负整数（辆）|
|departures|对象数组，1 至 100000 条，按 slot 非递减排列|
|departures[].id|唯一非空字符串，区分大小写，须可打印且无首尾空格|
|departures[].slot|发车时段 s，整数 0 ≤ s < H，同一时段可多批|
|departures[].count|本批发车辆数，非负整数|
|departures[].lag|归还时滞 L，非负整数，单位为时段|

## 规则与边界

假设已进入稳态，计入往期未归还车辆。每批占用从 s 开始的 L 个时段，归还时段可立即复用。
L 为 0 时无占用。每个完整周期给所有时段增加 count，余段从 s 循环累加。
各批相加取峰值，除以 1 − r，有余数即进一。仅展示百分比按 ROUND_HALF_UP 保留两位小数。
未模拟临时停运、车型不可互换或调车空间约束。

|现有总量与需求比较|结果|严格退出码|
|---|---|---|
|小于|CRITICAL / FLEET_SHORTAGE|2|
|相等且需求为正|WARNING / NO_HEADROOM|0|
|大于、均为零或未提供现有总量|无告警|0|

## JSON 输出

|字段|类型及含义|
|---|---|
|title、policy、disclaimer|字符串，名称、拟议参数标记、辅助工具声明|
|horizon|整数，周期时段数|
|reserve、available_fraction|十进制字符串，精确预留比例与可用比例|
|reserve_pct|两位小数字符串，预留百分数，不含百分号|
|commitments|整数数组，按 0 至 H−1 排列的占用辆数|
|peak、required_fleet|整数，峰值占用与所需保有量（辆）|
|peak_slots|整数数组，全部峰值时段，含并列|
|fleet|整数或 null，现有总量或未提供|
|alerts|对象数组，无告警时为空，每项含字符串 level、code、message，分别为级别、代码、中文提示|

## 资源索引

- `engine.py` 提供命令行核算与报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
