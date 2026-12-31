---
name: aircraft-payload-range
display_name: "航班载荷航程约束拐点"
version: "1.0.0"
description: "Estimate structural payload, takeoff breakpoint and tank-limited range under linear fuel burn."
description_zh: "使用线性耗油假设测算结构载荷、满载拐点、油箱航程和分距离载荷包线。"
---
# 航班载荷航程约束拐点

适用于方案比选、满载航程核对及减载测算。所有参数和限值均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成最终审计结论，不用于实际配载或飞行放行。
假定每公里耗油恒定，储备油全程保留。未模拟风、爬升、重心、跑道或着陆限制。

## 使用示例

在仓库根目录运行。Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input` 二选一。输入为 UTF-8 JSON 文件，路径 `-` 表示标准输入。
`--format` 可选 json 或 md，默认 md。输入或参数错误返回 1。
成功生成报告默认返回 0。启用 `--strict-exit` 后，任一 CRITICAL 返回 2（含演示），仅 OK 或 WARNING 返回 0。

示例 input.json 如下。

```json
{
  "empty_kg": 40000,
  "mzfw_kg": 60000,
  "mtow_kg": 75000,
  "tank_kg": 25000,
  "reserve_kg": 3000,
  "burn_kg_per_km": "4",
  "points": [
    {"id": "A", "distance_km": 3000},
    {"id": "B", "distance_km": 4500}
  ]
}
```

示例结构载荷上限为 20000 kg，理论拐点和满载航程均为 3000 km，
油箱航程和空载最大航程均为 5500 km。A 恰在拐点，B 可载 14000 kg，严格模式返回 0。

## 输入约定

根对象和测点对象的字段均必填，拒绝未知字段及重复键。
数值可用 JSON 数字或十进制字符串，非负，整数部分 1 至 24 位，小数部分可省略或为 1 至 12 位。
仅接受 ASCII 数字、可选前置负号和小数点，负零归零。拒绝空白、科学计数、布尔值和非有限值。

|字段|含义与约束|
|---|---|
|empty_kg|空机质量 E，正数|
|mzfw_kg|最大零燃油质量 Z，Z ≥ E|
|mtow_kg|最大起飞质量 M，M ≥ Z|
|tank_kg|可用油箱容量 T，以燃油质量计，正数|
|reserve_kg|储备油 R，0 ≤ R ≤ min(T, M−E)，等于上界仅可达零距离|
|burn_kg_per_km|单位距离耗油 b，正数|
|points|非空测点数组，按原始距离严格递增|
|points[].id|区分大小写且唯一，1 至 64 个英文字母、ASCII 数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|points[].distance_km|距离 d，可从零开始|

## JSON 输出与规则

顶层 `title`、`policy`、`disclaimer` 分别为标题、拟议参数标记和辅助工具声明字符串。
所有测算数值按 ROUND_HALF_UP 保留至多两位小数，以普通十进制字符串输出，去掉末尾小数零。
判定始终使用未舍入值，显示相同的测点用 id 区分。

|顶层字段|计算方式|
|---|---|
|structural_payload_kg|结构载荷 S = Z−E|
|takeoff_knee_km|理论拐点 (M−Z−R)/b，可能在油箱航程外|
|full_payload_range_km|理论拐点和油箱航程的较小值|
|tank_range_km|仅计油箱的航程 (T−R)/b|
|max_range_km|空载最大航程 (min(T,M−E)−R)/b|
|points|保持输入顺序的测点对象数组|

M−Z < R 时，零距离也无法满载，理论拐点和满载航程均为 null。
每个测点包含 `id`、`distance_km`、`required_fuel_kg`（F = R + bd）、
`max_payload_kg`、`level` 和 `code`。记起飞剩余载荷为 L = M−E−F。

|条件|level|code|最大载荷|
|---|---|---|---|
|F > T 且 L < 0|CRITICAL|BOTH|null|
|F > T 且 L ≥ 0|CRITICAL|TANK|null|
|F ≤ T 且 L < 0|CRITICAL|TAKEOFF|null|
|F ≤ T 且 0 ≤ L < S|WARNING|REDUCED|L|
|F ≤ T 且 L = S|OK|KNEE|S|
|F ≤ T 且 L > S|OK|STRUCTURAL|S|

## 资源索引

- `engine.py` 提供命令行、内置演示和两种报告。
- `test_engine.py` 验证边界、输入校验、文档示例和退出码。
