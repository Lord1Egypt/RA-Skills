---
name: legal-fee-lodestar
display_name: "诉讼律师费基准额核减复核"
version: "1.0.0"
description: "Review excluded hours, approved hourly rates, labor adjustments, expenses and award differences."
description_zh: "按角色核准费率复算诉讼律师费，标出超额核减和裁定差额。"
---
# 诉讼律师费基准额核减复核

用于工时清单复算与裁定金额核对。仅作辅助测算，须由人工复核，不构成最终审计结论或法律意见。
核准费率、倍率和差额判定口径均标记为 **拟议 / PENDING_POLICY_PARAM**。
工具不判断工时、费用或倍率的法律依据，也不验证凭证或识别不同编号下的重复工作。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "rates": {"主办": "600", "助理": 240},
  "entries": [
    {"id": "A", "role": "主办", "hours": 12.5, "excluded_hours": "1.5"},
    {"id": "B", "role": "助理", "hours": "5", "excluded_hours": 1}
  ],
  "multiplier": "1.25",
  "expenses": "320.00",
  "award": "9770.00"
}
```

本例剩余 15 小时，基准额 7560.00 元，调整后人工费 9450.00 元，复核额 9770.00 元，差额 0.00 元，无告警。
内置演示另含超额核减和裁定差额，严格模式返回 2。

--demo 与 --input 路径必选其一。--format 可选 json（默认）或 md。
有效输入默认退出 0，--strict-exit 遇 CRITICAL 返回 2，无严重冲突返回 0。
参数、文件或数据无效时向标准错误输出提示，退出 1。-h 或 --help 显示帮助。

## JSON 输入

UTF-8，可带 BOM。各层字段全部必填，不接受额外字段或重复键。
数值允许 JSON 数字或普通十进制字符串，非负，整数部分 1 至 30 位，小数部分可省略或为 1 至 6 位。
负零按零处理。禁止布尔值、空白填充、正号、指数和非有限数。
编号与角色名限 1 至 64 个基本汉字（U+4E00 至 U+9FFF）、英文字母、数字、下划线或短横线，区分大小写。

|字段|类型与含义|
|---|---|
|rates|对象，1 至 10000 个角色名映射至核准小时费率（元/小时）|
|entries|数组，1 至 10000 条工时对象|
|entries[].id|唯一明细编号字符串|
|entries[].role|角色名字符串，必须在 rates 中|
|entries[].hours / excluded_hours|申报小时数与申报核减小时数，均为数值|
|multiplier|人工费倍率数值，允许零|
|expenses / award|另计费用合计与待核对裁定额，均为元，必须是整分的非负数值|

## 计算与边界

各行剩余工时取申报减核减与零的较大值。逐行乘核准费率后求和得到基准额。
仅基准额乘倍率，再加费用得到复核额。全程 Decimal，中间展示值不参与后续运算。
金额按 ROUND_HALF_UP 保留两位小数，行展示值之和可能与合计相差若干分。
差额为裁定额减已舍入的复核额。

|比较项|小于|等于|大于|
|---|---|---|---|
|核减对申报|保留差额工时|剩余零，无告警|剩余零，超出量单列，EXCESS_EXCLUSION|
|裁定额对复核额|负差，AWARD_MISMATCH|无差额告警|正差，AWARD_MISMATCH|

两类告警均为 CRITICAL，可同时出现。超额时仅作暂算，超额部分不跨行抵扣。

## JSON 输出

顶层对象的数值均为十进制字符串，金额固定两位，工时、费率及倍率去除无效尾零。

|字段|内容|
|---|---|
|title / policy / disclaimer|标题、拟议标记、人工复核声明字符串|
|entries|按输入顺序输出明细对象数组|
|entries[].id / role / hours / excluded_hours|编号、角色、申报与申报核减小时数|
|entries[].excess_hours / allowed_hours / rate / labor|超额小时、剩余小时、小时费率、该行基准额|
|allowed_hours / lodestar|合计剩余小时、基准额|
|multiplier / adjusted_labor / expenses|倍率、调整后人工费、另计费用|
|expected_award / award / difference|复核额、裁定额、有符号差额|
|alerts|告警对象数组，无告警为空数组。每项含 level（CRITICAL）、code（见边界表）、message（中文说明）三个字符串|

## 资源索引

- `engine.py` 提供离线命令行、内置演示及两种报告。
- `test_engine.py` 提供标准库单元测试和命令行回归测试。
