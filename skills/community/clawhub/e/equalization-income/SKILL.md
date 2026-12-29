---
name: equalization-income
display_name: "基金申购收益平准核算"
version: "1.0.0"
description: "Split a single fund distribution into capital return and earned income by lot."
description_zh: "按原持有和新申购批次拆分派发额，检查负应计、重复编号及返还封顶。"
---
# 基金申购收益平准核算

适用于同一基金单次分配的批次复核。仅供辅助核算，不构成最终审计结论。
不推断持有日期、跨期结转、税费或实际付款情况。请只使用脱敏编号。

## 使用示例

在技能目录使用 Python 3.10+。将下例保存为 UTF-8 的 input.json（可带 BOM）。

```json
{
  "distribution_per_unit": "0.08",
  "lots": [
    {"lot_id": "A", "kind": "original", "units": 1000, "accrued_per_unit": 0},
    {"lot_id": "B", "kind": "incoming", "units": "250.50", "accrued_per_unit": "0.03"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件无预警，派发 100.04 元，本金返还 7.52 元，实得收益 92.52 元。
内置演示另含封顶、重复及负应计，严格模式返回 2。

必选且互斥的来源为 `--input <path.json>` 和 `--demo`。
`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
正常或仅 WARNING 返回 0。存在 CRITICAL 时加 `--strict-exit` 返回 2，否则返回 0。
参数、文件、结构或数值格式无效时向标准错误输出错误并返回 1。

## 输入

示例中的字段全部必填，禁止额外字段和重复键。根对象含以下字段。

- `distribution_per_unit` 为每份分配额（元），须非负。
- `lots` 为非空对象数组，每项含以下四个字段。
  - `lot_id` 为区分大小写的字符串，1 至 64 个字符，限 ASCII 字母、数字、下划线、点、短横线和汉字 U+4E00 至 U+9FFF。
  - `kind` 取 original（原持有）或 incoming（新申购）。
  - `units` 为正份额，可含小数。
  - `accrued_per_unit` 为申购时每份应计收益（元），原持有填零。

数值接受 JSON 数字或普通十进制字符串，可带负号，整数部分 1 至 40 位，小数部分如有为 1 至 24 位。
仅接受 ASCII 数字，拒绝空白、布尔值、非有限数和指数表示。负零归零。

## 规则与边界

以下口径和阈值均为拟议 / PENDING_POLICY_PARAM。设每份应计为 A，每份分配为 D。

|条件|处理|提示|
|---|---|---|
|编号跨全部批次重复|同号记录全部排除|CRITICAL DUPLICATE_LOT|
|A < 0|排除此批|CRITICAL NEGATIVE_ACCRUAL|
|原持有 A > 0|排除此批|CRITICAL ORIGINAL_CONFLICT|
|原持有 A = 0|全额为收益|无|
|新申购 0 ≤ A < D|每份返还 A|无|
|新申购 A = D|每份返还 D|无|
|新申购 A > D|每份返还 D|WARNING CAPPED|

仅对未排除批次检查封顶。逐批以份额乘 D 和每份返还额，分别按 ROUND_HALF_UP 保留两位得到派发额和本金返还。
实得收益取两者之差，承担舍入尾差。汇总直接加总逐批金额。存在排除项时只能视为有效批次小计。

## 输出

Markdown 展示提示、有效明细和分类汇总。JSON 根对象如下。

- `title`、`policy`、`disclaimer` 为标题、拟议标记和辅助核算声明字符串。
- `distribution_per_unit` 为每份分配额。
- `lots` 按输入顺序列出有效项，含从 1 起的整数序号 `index`、输入四字段、
  每份返还 `returned_per_unit` 及下述三个金额字段。份额和每份数值均为去除小数末尾零的十进制字符串。
- `totals` 含 `original`、`incoming` 和 `all` 三个对象，各含同样三个金额字段，空组金额为零。
  `payout` 为派发额，`capital_return` 为本金返还，`earned_income` 为实得收益，均为两位小数字符串（元）。
- `alerts` 为数组，每项含输入整数序号 `index`、字符串 `lot_id`、级别 `level`、规则码 `code` 和中文说明 `message`。无提示时为空数组。

## 资源索引

- `engine.py` 离线计算及命令行报告。
- `test_engine.py` 边界、文档示例及命令行回归测试。
