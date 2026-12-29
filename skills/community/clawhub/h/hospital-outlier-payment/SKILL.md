---
name: hospital-outlier-payment
display_name: "住院高额费用追加支付核算"
version: "1.0.0"
description: "Estimate per-case outlier supplements and flag invalid shares or payment discrepancies."
description_zh: "按收费与成本比估算住院成本，核算超额部分的追加支付并核对实付。"
---
# 住院高额费用追加支付核算

适用于逐例测算与已付追加款复核。全部政策参数及门槛均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助核算，须人工复核参数与原始凭据，不构成最终审计或支付决定。
工具不判断病例资格，不校验政策来源，不合并跨例差额。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方 JSON 保存为 `cases.json`。

```text
python -X utf8 scripts/engine.py --input cases.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "cases": [
    {
      "case_id": "A",
      "charges": "80000",
      "cost_ratio": "0.65",
      "base_payment": "30000",
      "fixed_loss": "10000",
      "marginal_share": "0.8",
      "paid_supplement": "9600"
    }
  ]
}
```

该例估算成本 52000.00 元，门槛 40000.00 元，超额 12000.00 元，应付追加 9600.00 元，差额 0.00 元，alerts 为空，退出码 0。

- `--demo` 和 `--input <path.json>` 必选其一。路径 `-` 读取标准输入。支持 UTF-8 和 UTF-8 BOM。
- `--format json|md` 默认 json。用 `-h` 或 `--help` 查看帮助。
- 默认成功生成报告返回 0。加 `--strict-exit` 时有 CRITICAL 返回 2，否则返回 0。演示含平账、多付和比例越界，严格模式返回 2。
- 参数、文件或输入无效返回 1，错误写入标准错误，不输出部分报告。

## 输入约定

根对象仅有 `cases` 数组（1 至 10000 例），每例必须且仅含下列字段。禁止重复键。
数值接受 JSON 数字或同形字符串，整数部分 1 至 30 位，小数部分可选 1 至 12 位，使用 ASCII 数字。
禁止前导多余零、正号、空白、指数、非有限数及布尔值。负零归零。金额以元计，须为非负整分，可附加尾零。

|字段|含义|
|---|---|
|case_id|唯一脱敏编号，区分大小写，1 至 64 个英文字母、数字、下划线或短横线|
|charges|收费金额|
|cost_ratio|非负成本比，可大于 1|
|base_payment|基础支付金额|
|fixed_loss|固定损失金额|
|marginal_share|边际分摊比例，按小数输入，0.8 表示 80%|
|paid_supplement|已付追加金额，不含基础支付|

## 规则与输出

JSON 根字段为 `title`（标题）、`policy`（参数标记）、`disclaimer`（复核声明）、`cases`（按原顺序）及 `alerts`（异常数组）。
每例回显七个输入字段，并增加下表的计算字段。金额输出为两位小数字符串，比例为去尾零的普通十进制字符串。
使用 Decimal 和 ROUND_HALF_UP，估算成本、超额展示到分，计算过程保留原精度。

|字段或条件|计算及边界|
|---|---|
|estimated_cost|收费 × 成本比|
|threshold|基础支付 + 固定损失|
|excess|成本小于或等于门槛取零，大于门槛取成本减门槛|
|due_supplement|超额 × 分摊比例，四舍五入到分。比例为 0 时应付零，为 1 时按全部超额计算|
|difference|应付追加减已付追加。正值 UNDERPAID，零无异常，负值 OVERPAID|
|比例小于 0 或大于 1|INVALID_SHARE，due_supplement 和 difference 均为 null，其他病例继续核算|

每项异常含 `case_id`、`level`（CRITICAL）、`code`（上表异常码）、`message`（中文说明）。Markdown 以“暂停”表示 null。

## 资源索引

- `engine.py` 提供核算、演示和报告。
- `test_engine.py` 覆盖数值边界、输入校验、文档示例及命令行。
