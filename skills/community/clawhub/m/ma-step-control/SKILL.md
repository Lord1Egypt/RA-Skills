---
name: ma-step-control
display_name: "分步收购原持股重估核算"
version: "1.0.0"
description: "Check stake progression, remeasure the prior interest and reconcile signed reserve recycling."
description_zh: "按给定门槛筛查分步收购，测算原持股重估损益和可转储备对权益的影响。"
---
# 分步收购原持股重估核算

适用于分步收购工作底稿复核。仅作辅助测算，不构成控制权认定或最终审计意见。
所有控制门槛均为**拟议 / PENDING_POLICY_PARAM**，须逐条提供，无默认值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将以下内容保存为 UTF-8 文件 input.json。

```json
{
  "cases": [
    {
      "id": "A",
      "prior_carrying_value": "820000",
      "control_date_fair_value": "905000",
      "recyclable_reserve": "-12500",
      "prior_stake": 0.30,
      "post_stake": 0.60,
      "control_cutoff": "0.51"
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例输入返回 0，重估收益 85000.00 元，损益增加 72500.00 元，储备增加 12500.00 元，
权益净增 85000.00 元，差额 0.00 元。演示另含未达门槛的 B，后两条命令分别返回 2、0。

- 必选且互斥的来源为 `--input <path.json>` 或 `--demo`。帮助用 `-h` 或 `--help`。
- `--format json|md` 默认 md。有效输入默认退出 0，加 `--strict-exit` 后任一 CRITICAL 返回 2，否则 0。
- 参数、文件、JSON 或字段格式错误一律退出 1，错误写入标准错误，整批不出报告。

## 输入结构

顶层对象仅含非空数组 cases，每项必须且只能包含下表字段，禁止重复键。

|字段|含义及约束|
|---|---|
|id|区分大小写的批内唯一字符串，1 至 64 个英文字母、数字、短横线或下划线|
|prior_carrying_value|原持股账面价值，非负，元|
|control_date_fair_value|控制日原持股的公允价值，非负，元，直接使用，无须再乘持股比例|
|recyclable_reserve|经确认可转入损益的原持股储备，元，保留正负号|
|prior_stake|增持前持股比例，0 至 1|
|post_stake|增持后持股比例，0 至 1|
|control_cutoff|控制门槛，大于 0 且不超过 1|

除 id 外，六个数值字段均可使用不加引号的 JSON 数值或加引号的十进制字符串。
**两种写法均要求整数部分 1 至 40 位，若有小数点，小数部分须为 1 至 30 位。**
按输入位数计数，负号不计，零也占位。两种写法均须完整匹配 `-?[0-9]{1,40}(?:\.[0-9]{1,30})?`，
其中不加引号的数值还须符合 JSON 语法，整数部分为多位时不能以 0 开头。
两种写法均禁止科学计数法（e 或 E）、非有限数和百分号。数值字符串内不得含任何空白，
包括首尾空白。JSON 结构中的合法空白不受影响。
不接受布尔值。所有字符串字段解码后均禁止 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F）。
负零归零。比例按原精度比较。

## 判定顺序与边界

每条独立判断，首个命中项阻断该条核算，其他记录继续。

|条件（按顺序）|处理|
|---|---|
|持股超出 [0,1] 或门槛超出 (0,1]|INVALID_FRACTION|
|原持股 = 0|NO_PRIOR_STAKE|
|增持后 ≤ 原持股|NO_INCREASE|
|原持股 ≥ 门槛，或增持后 < 门槛|NO_CONTROL_EVENT|
|0 < 原持股 < 门槛 ≤ 增持后 ≤ 1|核算，包括刚好达标|

## JSON 输出与勾稽

顶层 title、policy、disclaimer 为标题、门槛标记和辅助工具声明字符串，cases 为原顺序数组。
每项含 id、inputs（六个同名输入数值的普通十进制字符串，去除小数末尾零）、
alerts（正常为空数组，阻断时含一个对象，level 为 CRITICAL，code 见上表，message 为中文说明）
及 result（阻断时为 null，正常时为下表对象）。Markdown 按记录列示同一结果。

|result 字段|计算方式，均为固定两位小数字符串，元|
|---|---|
|remeasurement_gain|控制日公允价值减原账面价值，差额按 ROUND_HALF_UP 到分|
|reserve_to_earnings|可转储备按 ROUND_HALF_UP 到分|
|earnings_change|重估损益加储备转入额|
|reserve_change|储备转入额取反|
|equity_change|损益变动加储备变动|
|reconciliation_difference|权益净变动减重估损益，应为 0.00|

只核对上述两项对权益的影响。使用者须另行确认控制事实、估值和储备可转性。
不计算税项、商誉、其他对价或完整合并分录。

## 资源索引

- `engine.py` 提供命令行、校验、核算与报告。
- `test_engine.py` 覆盖边界、异常输入、文档示例和命令行退出码。
