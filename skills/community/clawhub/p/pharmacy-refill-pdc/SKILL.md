---
name: pharmacy-refill-pdc
display_name: "处方续配覆盖天数核算"
version: "1.0.0"
description: "Calculate PDC and coverage gaps from de-identified refill records, carrying forward overlapping supplies within each therapy."
description_zh: "用于续配重叠顺延、合格观察日去重核算和覆盖缺口复核。"
---
# 处方续配覆盖天数核算

仅作辅助核算，不代表实际服药情况，不构成最终审核结论或医疗建议。
一次输入一个脱敏对象。多疗法按任一疗法覆盖计算，若需单疗法结果请分开运行。

## 使用示例

Python 3.10+，在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 input.json。

```json
{
  "observation_start": 1,
  "observation_end": 11,
  "excluded_days": [5],
  "threshold": "0.8",
  "fills": [
    {"id": "F1", "therapy": "A", "fill_day": 1, "days_supply": 5},
    {"id": "F2", "therapy": "A", "fill_day": 4, "days_supply": 4}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

文件示例中 F2 顺延到第 6 至 9 日。排除第 5 日后覆盖 8/10 天，PDC 为 0.8000，
第 10 至 11 日缺口仅触发 WARNING，退出码 0。内置演示覆盖 21/28 天，严格模式返回 2。

## 输入约定

- `--demo` 和 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
  `--strict-exit` 仅在有 CRITICAL 时将成功计算的退出码从 0 改为 2。
  参数、文件或输入错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。
- 根对象必填 observation_start、observation_end（含首尾的非负整数日序号，起日 ≤ 止日）和 fills 数组。
  日期使用同一连续日轴。fills 可为空，按 fill_day 全局非降序，同日按输入顺序处理。
- 每条记录必填 id（全局唯一）、therapy（疗法分组）、fill_day（非负整数日）、days_supply（正整数天）。
  两种标识区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FA5 汉字。
- 可选 excluded_days 默认为空数组，填观察期内不重复的整数日，至少保留一个合格日。
  可选 threshold 为 0 至 1 的比例，默认 0.8。默认和自定阈值均为**拟议 / PENDING_POLICY_PARAM**。
- 数值支持 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，可带 1 至 12 位小数。
  整数接受全零小数部分，负零归零。拒绝布尔、指数、非有限值、未知字段及重复键。

## 核算与边界

同疗法实际起日取续配日与上次止日次日的较大者，止日为起日加供药天数减一。
观察期前的余量参与顺延，期后的覆盖不计入统计。排除日不暂停供药。
各疗法覆盖区间取并集，再与合格日求交。未覆盖的连续合格日构成缺口，排除日会分隔缺口。
PDC 为覆盖天数除以合格天数，Decimal 按 ROUND_HALF_UP 显示四位小数，判定使用精确交叉乘积。

|未舍入 PDC 与拟议阈值|预警|严格退出码|
|---|---|---|
|小于|WARNING COVERAGE_GAP 和 CRITICAL LOW_PDC|2|
|等于|仅有缺口时发出 WARNING COVERAGE_GAP|0|
|大于|仅有缺口时发出 WARNING COVERAGE_GAP|0|

## 输出字段

JSON 为单个对象，数值均为十进制字符串，日序号和天数无小数尾缀。Markdown 展示相同核算结果。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、阈值状态、辅助核算声明|
|observation_start、observation_end、excluded_days|观察边界及升序排除日数组|
|eligible_days、covered_days、gap_days|合格、覆盖和缺口天数|
|pdc、threshold|显示比例、判定阈值|
|schedule|按输入顺序的对象数组，含 id、therapy、fill_day、days_supply、start、end，后两项为未裁剪的实际起止日|
|gaps|按日期排序的缺口对象数组，每项含 start、end、days，首尾均计入|
|alerts|预警对象数组，每项含 level、code、message，无预警时为空|

## 资源索引

- `engine.py` 提供本地命令行核算与报告。
- `test_engine.py` 验证边界、输入、退出码及文档示例。
