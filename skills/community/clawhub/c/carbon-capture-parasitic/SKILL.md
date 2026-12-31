---
name: carbon-capture-parasitic
display_name: "碳捕集净减排能耗核算"
version: "1.0.0"
description: "Calculate retained carbon, auxiliary electricity emissions and cost per avoided tonne."
description_zh: "按场景扣除封存泄漏与辅助用电排放，识别净减排非正的方案。"
---
# 碳捕集净减排能耗核算

用于方案比选、能耗复核和单位减排成本测算。仅供辅助测算，仅扣除辅助用电排放，不构成最终审计或减排认证结论。
各场景独立，输入应使用相同核算期和排放口径。不另计热耗、运输、建设等生命周期排放。
未确认政策限值均为拟议 / PENDING_POLICY_PARAM，本工具不设置政策达标线。

## 使用示例

Python 3.10+，在技能目录执行。将下方示例保存为 UTF-8 的 input.json。

```json
{
  "scenarios": [{
    "id": "A",
    "baseline_tonnes": 10000,
    "capture_fraction": 0.9,
    "storage_leakage_fraction": "0.01",
    "aux_mwh_per_captured_tonne": "0.3",
    "power_emission_factor": "0.5",
    "incremental_cost": 900000
  }]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例 A 捕集 9000 t，留存 8910 t，用电 2700 MWh，排放 1350 t，净减排 7560 t，单位成本 119.05 元/t，退出 0。
演示另含 B，净减排为 -810 t，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认 json。md 输出中文核算表和风险提示。
- 成功默认退出 0。启用 `--strict-exit` 后任一 CRITICAL 退出 2，无严重项退出 0。参数、文件或数据无效退出 1，错误写入 stderr。

## JSON 输入

根对象仅含非空数组 `scenarios`。每项为含下表全部字段的对象，拒绝额外字段、重复键和重复 ID。

|字段|含义及边界|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|baseline_tonnes|基线排放，t CO₂，≥ 0|
|capture_fraction|捕集比例，[0,1]|
|storage_leakage_fraction|捕集量中泄漏的比例，[0,1]|
|aux_mwh_per_captured_tonne|每吨捕集量的辅助电耗，MWh/t，≥ 0|
|power_emission_factor|用电排放因子，t CO₂/MWh，≥ 0|
|incremental_cost|本期增量总成本，元，≥ 0，由调用方计入相关电费|

数值使用普通 JSON 十进制数或相同写法的字符串。整数最多 50 位，小数最多 30 位，属于解析精度限制。
拒绝布尔值、非有限数、指数、前导加号、多余前导零和字符串内空白。负零统一为 0。

## JSON 输出与边界

顶层 `title`、`policy`、`disclaimer` 为标题、拟议参数标记和免责声明字符串。
`results` 按原顺序返回输入七字段及以下字段。数值均为无指数、去尾零的十进制字符串，单位成本不可用时为 null。

|字段|计算规则|
|---|---|
|gross_captured_tonnes|基线 × 捕集比例|
|retained_tonnes|捕集量 × (1 − 泄漏比例)|
|auxiliary_mwh|捕集量 × 每吨辅助电耗|
|auxiliary_emissions_tonnes|辅助用电 × 用电排放因子|
|avoided_tonnes|留存量 − 用电排放|
|cost_per_avoided_tonne|仅净减排为正时用增量总成本除以净减排量，ROUND_HALF_UP 至分，中间量不舍入|

|净减排量|单位成本|风险|
|---|---|---|
|小于 0|不可用|CRITICAL，净增排|
|等于 0|不可用|CRITICAL，无净减排|
|大于 0|计算，允许零成本|无|

`alerts` 为数组，无风险时为空。每个非正场景一项，包含字符串 `id`、`level`（CRITICAL）、`code`（NONPOSITIVE_AVOIDANCE）、`message`（中文说明）。

## 资源索引

- `engine.py` 提供命令行核算与报告。
- `test_engine.py` 覆盖边界、输入、报告及进程退出码。
