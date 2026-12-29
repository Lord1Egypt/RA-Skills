---
name: procedure-rank-reduction
display_name: "同次多项诊疗支付折减复核"
version: "1.0.0"
description: "Rank eligible procedures per encounter, preserve exemptions and flag payment differences beyond tolerance."
description_zh: "按次排序核定额，保留豁免行全额，逐行折减取分并核对实付差额。"
---
# 同次多项诊疗支付折减复核

适用于已有逐行核定额、豁免标记和每次实付总额的对账。折减系数与容差均为
**拟议 / PENDING_POLICY_PARAM**，由调用方提供。仅供辅助复核，不构成最终审计或支付决定。
本工具不判定豁免资格、就诊归属或政策适用性。请仅输入脱敏标识。

## 使用示例

在技能目录下用 Python 3.10+ 运行。将下方 JSON 保存为 UTF-8 的 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format` 可选 json 或 md，默认 md。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 退出 2，否则退出 0。
参数或输入无效时退出 1，错误写入标准错误流。演示含一次通过和一次超差。

```json
{
  "rank_factors": {"1": "1", "2": "0.5"},
  "tolerance": "0.01",
  "encounters": [
    {
      "encounter_id": "E-A",
      "payment": "175.02",
      "lines": [
        {"line_id": "B", "allowance": "50.01", "exempt": false},
        {"line_id": "A", "allowance": 100, "exempt": false},
        {"line_id": "X", "allowance": 50, "exempt": true}
      ]
    }
  ]
}
```

示例按 A、B、X 输出，应付分别为 100.00、25.01、50.00 元，合计 175.01 元。
差额 0.01 元，状态 OK，critical_count 为 0，严格模式退出 0。

## JSON 输入

各层字段均必填，拒绝重复键和额外字段。金额单位为元，非负且最多两位小数。
金额和系数接受 JSON 数字或普通十进制字符串，最多 48 位数字（含小数部分），
允许负零并归零。拒绝布尔数值、指数、非有限值、加号、空白及缺整数部分的小数。

|位置|字段与约束|
|---|---|
|根对象|rank_factors 为位次到系数的对象，键为从 "1" 起连续的十进制整数字符串，无前导零。tolerance 为金额。encounters 为非空数组|
|encounters 每项|encounter_id 全局唯一，payment 为该次实付总额，lines 为非空数组|
|lines 每项|line_id 在同次内唯一，allowance 为核定额，exempt 仅接受 true 或 false|

两类 ID 均为非空字符串，拒绝首尾空白、C0、DEL、C1、行分隔符、段分隔符和孤立代理码。

## 复核规则与边界

每次独立从第 1 位开始。非豁免行按核定额降序，同额按 ID 的 Unicode 码点升序。
豁免行随后按相同顺序列出，不占位。每行核定额乘系数后用 Decimal ROUND_HALF_UP
四舍五入到分，再按次求和。各次差额独立判断，不能相互抵消。

|条件|结果|
|---|---|
|系数等于 0 或 1，或在两者之间|有效，包括未用的连续位次|
|任一系数越界、位次断档或所需位次缺失|整批输入无效。全部豁免时允许空系数对象|
|绝对差额小于或等于容差|OK|
|绝对差额大于容差|CRITICAL|

## JSON 输出

金额是固定两位小数的字符串，系数是去除小数末尾零的十进制字符串。

|位置|字段|
|---|---|
|根对象|title 技能名、policy 拟议标记、disclaimer 辅助声明、tolerance、rank_factors、encounters（输入顺序）、critical_count（超差次数，整数）|
|encounters 每项|encounter_id、lines、expected 应付合计、payment 实付、variance 实付减应付、absolute_variance 差额绝对值、status（OK 或 CRITICAL）|
|lines 每项|line_id、allowance、exempt、rank（整数，豁免为 null）、factor（豁免为 "1"）、payable 行应付|

## 资源索引

- `engine.py` 提供离线计算、演示与中文 Markdown 报告。
- `test_engine.py` 包含规则、文档示例与命令行回归测试。
