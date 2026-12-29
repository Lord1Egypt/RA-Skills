---
name: steam-flash-recovery
display_name: "冷凝水闪蒸回收与补汽节约"
version: "1.0.0"
description: "Estimate flash steam, residual liquid, demand-limited savings and excess claims."
description_zh: "按比焓测算冷凝水闪蒸量、余液、余汽和补汽节约额，核对超额申报。"
---
# 冷凝水闪蒸回收与补汽节约

适用于已知进出口比焓、同期可替代补汽需求和单价的方案比选或申报复核。
仅作辅助测算，不构成最终审计结论。项目参数均标为拟议 / PENDING_POLICY_PARAM，无预设政策阈值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将下方 JSON 保存为 `input.json`。

```json
{
  "cases": [
    {
      "id": "工况甲",
      "mass_unit": "kg",
      "condensate_kg": 1000,
      "h": 640,
      "l": 420,
      "v": 2620,
      "demand_kg": 80,
      "cost_per_kg": "0.28",
      "claimed_displaced_kg": 80
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例闪蒸比例 0.1，闪蒸汽 100 kg，余液 900 kg，替代 80 kg，余汽 20 kg，节约 22.4 元，无告警。
内置演示另含超额申报，严格模式返回 2。

- `--input <path.json>` 与 `--demo` 必选其一。用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认 md。输入或参数无效时向标准错误输出原因并返回 1。
- 成功输出默认返回 0。启用 `--strict-exit` 时，存在 CRITICAL 返回 2，其余成功报告返回 0。

## JSON 输入

UTF-8，可带 BOM。根对象仅含非空数组 `cases`，每项为独立工况对象。拒绝重复键及未知字段。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的控制字符。

|字段|含义与约束|
|---|---|
|id|必填唯一字符串，区分大小写，1 至 64 个基本汉字（U+4E00 至 U+9FFF）、英文字母、数字、下划线或短横线|
|mass_unit|可选，仅允许 kg，默认 kg|
|condensate_kg|必填，冷凝水质量 kg|
|h、l、v|均必填，依次为进口、出口液相、出口汽相比焓，统一 kJ/kg，同一基准|
|demand_kg|必填，同期可替代补汽需求 kg|
|cost_per_kg|必填，补汽单价元/kg|
|claimed_displaced_kg|可选，申报替代量 kg，仅用于核对|

数值接受非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 36 位，可附小数点及 1 至 18 位小数。
负零归零。JSON 数字和数字字符串均禁止科学计数法。禁止布尔值、非有限数、空白及正号。零进料、零需求和零单价均可测算。

## 规则与边界

|条件|处理|
|---|---|
|v ≤ l、h < l 或 h > v|整批输入无效|
|h = l、l < h < v、h = v|闪蒸比例 x = (h − l)/(v − l)，分别为 0、介于 0 和 1、1|
|闪蒸汽 F = 进料 × x|余液 = 进料 − F|
|F < 需求、F = 需求、F > 需求|替代量分别为 F、F、需求。余汽 = F − 替代量|
|申报量 ≤ 替代量或未申报|无告警|
|申报量 > 替代量|CRITICAL，仍按替代量 × 单价计算节约额|

采用 Decimal 和 ROUND_HALF_UP。以未舍入值比较和计价，比例、计算质量、金额分别独立舍入至 12、6、2 位小数，显示合计可能有尾差。
假设等焓闪蒸且可同期等质量替代，余汽不抵扣。未校验物性来源、蒸汽品质、管损或设备成本，节约额为理论毛额。

## Markdown 输出（默认）

回收与节约表按输入顺序列出工况，未申报时申报量显示为“—”。申报核对仅列出超额申报，无告警时显示“未发现超额申报”。
表格和告警均用行内代码保留工况 ID 原文。例如将示例复制为两项，`A` 申报 80 kg、`__A__` 申报 81 kg 时，仅 `__A__` 触发 CRITICAL / OVERCLAIM，严格模式返回 2。

## JSON 输出

- 根对象含 `title`（标题）、`policy`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助测算声明）、`results` 和 `alerts`。
- `results` 按输入顺序输出对象。原值字段为 `id`、`condensate_kg`、`demand_kg`、`cost_per_kg`、`claimed_displaced_kg`（缺省为 null）。
- 每项另含 `flash_fraction`（比例）、`flash_vapor_kg`（闪蒸汽）、`residual_liquid_kg`（余液）、`displaced_kg`（替代量）、`surplus_vapor_kg`（余汽）、`savings`（节约元）。所有数值输出为去除小数末尾零的十进制字符串。
- `alerts` 为数组，无告警时为空。每项含 `id`、`level`（CRITICAL）、`code`（OVERCLAIM）、`message`（中文说明）。

## 资源索引

- `engine.py` 命令行入口、计算与报告
- `test_engine.py` 边界、输入校验及 CLI 回归测试
- `SKILL.md` 参数和示例
