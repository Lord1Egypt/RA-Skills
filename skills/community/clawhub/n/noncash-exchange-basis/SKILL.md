---
name: noncash-exchange-basis
display_name: "非货币交换入账基础核算"
version: "1.0.0"
description: "Calculate acquired basis and disposal gain and reconcile rounded entries by exchange."
description_zh: "按指定计量模式计算换入基础与处置损益，逐笔复核借贷差额。"
---
# 非货币交换入账基础核算

适用于已指定计量模式、需核对补价方向、处置损益或借贷合计的交换。
仅为辅助核算工具，不构成最终审计意见。未确认政策参数均为拟议 / PENDING_POLICY_PARAM。
不判断计量模式适用性、估值可靠性、税费处理或多项资产分摊。假设直接成本均可计入基础且已支付。

## 使用示例

在技能目录执行。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```json
{
  "exchanges": [
    {
      "id": "X",
      "basis_mode": "fair",
      "book_value": "800.00",
      "fair_value": 920,
      "cash_paid": -50,
      "direct_costs": "8.25"
    }
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例 X 选用 920.00，换入基础 878.25，处置收益 120.00，借贷合计各 928.25，无预警。
演示另含负基础，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一，`--input -` 读取 UTF-8 标准输入。
- `--format json|md` 默认 json。`-h` 或 `--help` 显示帮助。
- 正常生成报告返回 0。加 `--strict-exit` 时有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
  参数、文件或数据无效返回 1，错误写入标准错误，无部分报告。

## 输入

根对象仅含非空数组 `exchanges`。每项严格包含以下六个字段，禁止重复键。

|字段|含义与约束|
|---|---|
|id|批内唯一文本，区分大小写|
|basis_mode|文本，精确匹配 carrying（账面）或 fair（公允）|
|book_value|换出账面价值，非负|
|fair_value|换出公允价值，非负|
|cash_paid|补价，支付为正，收取为负，无补价填零|
|direct_costs|直接成本，非负|

文本非空，无首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码。
金额单位为元，接受 JSON 数字或同格式字符串。仅普通十进制，整数部分 1 至 60 位，
小数部分可省略或 1 至 30 位。拒绝多余前导零、正号、空白、指数、布尔和非有限数。
位数限制为计算容量。负零归零。

## 规则与边界

以未舍入金额计算。选用金额取指定模式对应的换出价值。
换入基础 = 选用金额 + 支付补价 + 直接成本。处置损益 = 选用金额 − 账面价值。

|条件|处理|
|---|---|
|模式未知|CRITICAL / UNKNOWN_MODE，不推断模式|
|基础 < 0|CRITICAL / NEGATIVE_BASIS，保留测算值，即使显示为 0.00 也告警|
|基础 = 0 或 > 0|正常复核，零金额分录省略|
|损益 < 0、= 0、> 0|分别借记损失、省略、贷记收益|
|借方合计 − 贷方合计 ≠ 0|WARNING / ROUNDING_DIFFERENCE，保留尾差，不自动调平|

换入资产记借方，换出账面价值和直接成本付款记贷方。收取补价记借方，支付记贷方。
逐项以 Decimal ROUND_HALF_UP 舍入到分，再汇总分录。报告中的展示金额可能已舍入。

## JSON 输出

- 根对象含 `title`、`policy`、`disclaimer` 三个文本、按输入顺序排列的 `results` 数组和 `alerts` 数组。
- 每条结果含全部六个输入字段，另含 `selected_amount`（选用金额）、`acquired_basis`（换入基础）、
  `disposal_gain`（有符号损益）、`entries`（分录数组）、`debit_total`、`credit_total` 和 `difference`（借减贷）。
  所有非空金额均为两位小数字符串。
- 分录含 `account`（acquired 换入、surrendered 换出、cash 补价、costs 成本付款、gain 收益、loss 损失）、
  `debit`（借方）、`credit`（贷方）。严重告警的该笔分录为空数组，两项合计和差额为 null。
  模式未知时选用金额、换入基础及损益也为 null。
- 每条告警含文本 `id`、`level`、`code`、`message`，级别和代码见边界表。无告警返回空数组。

## 资源索引

- `engine.py` 提供命令行、示例和报告。
- `test_engine.py` 覆盖核算、校验及命令行回归测试。
