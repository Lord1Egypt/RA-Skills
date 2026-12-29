---
name: injection-shot-cushion
display_name: "注塑机射胶行程余量核算"
version: "1.0.0"
description: "Calculate shot mass, melt volume and remaining screw travel after cushion."
description_zh: "按型腔、流道、熔体密度与螺杆参数核算射胶行程，标记行程不足及无效密度或直径。"
---
# 注塑机射胶行程余量核算

用于换模、调整腔数或料垫时的几何初核。仅供工艺核算辅助，不构成最终审核或开机许可。
料垫与判定规则均为拟议 / PENDING_POLICY_PARAM。未建模泄漏、压缩、压力限制或实际设备效率。

## 使用示例

使用 Python 3.10+，在本技能目录执行。将下方 JSON 保存为 UTF-8 文件 shot.json。

```json
{
  "shots": [{
    "id": "A",
    "part_mass_g": "12.5",
    "cavities": 4,
    "runner_mass_g": "6.52",
    "melt_density_g_cm3": "0.9",
    "screw_diameter_mm": 40,
    "stroke_mm": 60,
    "cushion_mm": 5,
    "pi": "3.14"
  }]
}
```

```bash
python -X utf8 engine.py --input shot.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例 A 每模 56.520 g，体积 62.800 cm³，面积 1256.000 mm²，需要 50.000 mm，余量 5.000 mm，状态 OK。
演示另含行程 55 和 50 mm 的 B、C，严格模式返回 2。

从 `--demo` 和 `--input <path.json>` 中选一个。可选 `--format json|md`，默认 json。
默认成功返回 0。加 `--strict-exit` 后如有 CRITICAL 返回 2，只有 OK 或 WARNING 返回 0。
文件、参数或输入格式错误均返回 1，错误写入标准错误，整批不出报告。使用 `--help` 查看帮助。

## 输入约定

顶层对象仅含非空数组 shots。每项为对象，下表各字段必填，拒绝多余字段及重复键。
除 id 外均接受 JSON 数字或十进制字符串，可带负号，整数部分必填，小数点后须有数字，
整数和小数部分各限 30 位 ASCII 数字。拒绝空白、布尔值、非有限数及指数写法。负零按零处理。

|字段|含义及范围|
|---|---|
|id|批内唯一、区分大小写的字符串，1 至 64 位 ASCII 字母、数字、下划线或短横线|
|part_mass_g|单件质量 g，正数|
|cavities|型腔数，正整数，接受 4.00|
|runner_mass_g|每模流道总质量 g，非负，仅加一次|
|melt_density_g_cm3|熔体密度 g/cm³，非正触发严重提示|
|screw_diameter_mm|螺杆直径 mm，非正触发严重提示|
|stroke_mm|可用总行程 mm，正数|
|cushion_mm|预留料垫 mm，非负，超过总行程按不足处理|
|pi|调用方给定的圆周率近似值，3 < pi < 4，精度由调用方确认|

## 计算与边界

每模质量 M = 单件质量 × 型腔数 + 流道总质量。体积 V = M / 熔体密度。
面积 A = pi × 螺杆直径² / 4。所需行程 L = V × 1000 / A，其中 1 cm³ = 1000 mm³。
余量 = 可用总行程 − L − 料垫。以未舍入值判定，显示 0.000 时仍应查看状态。

|条件|status|alerts 提示|
|---|---|---|
|密度或直径 ≤ 0|CRITICAL|熔体密度非正、螺杆直径非正，按命中项列出，停止余量判定|
|余量 < 0|CRITICAL|扣除料垫后行程不足|
|余量 = 0|WARNING|扣除料垫后无剩余行程|
|余量 > 0|OK|空数组|

## 输出约定

JSON 顶层为 title（中文标题）、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助声明）
三个字符串及 results（按输入顺序排列的对象数组）。每项包含以下字段。

|字段|类型与含义|
|---|---|
|id, cavities|原 ID 字符串、整数腔数|
|shot_mass_g|每模质量 g|
|melt_volume_cm3|体积 cm³，密度非正时为 null|
|screw_area_mm2|面积 mm²，直径非正时为 null|
|required_stroke_mm, margin_mm|所需行程及剩余行程 mm，密度或直径非正时均为 null|
|status, alerts|状态字符串、中文提示字符串数组|

质量、体积、面积和行程的有效结果为固定三位小数字符串，Decimal 按 ROUND_HALF_UP 舍入。
Markdown 表格用 — 表示 null。

## 资源索引

- `engine.py` 提供命令行、计算及报告。
- `test_engine.py` 覆盖数值边界、输入校验、文档示例及命令行。
