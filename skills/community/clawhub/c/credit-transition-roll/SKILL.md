---
name: credit-transition-roll
display_name: "信用等级迁徙敞口推演"
version: "1.0.0"
description: "Validate a credit transition matrix and roll surviving exposures forward with origin-grade recoveries."
description_zh: "校验迁徙矩阵，逐期推演存续余额、新增违约、回收与累计损失。"
---
# 信用等级迁徙敞口推演

适用于固定周期、固定矩阵的信用组合情景分析。仅供辅助推演，须人工复核，不构成最终审计结论。
限额为拟议 / PENDING_POLICY_PARAM，无内置业务限额。示例为脱敏假设。

## 使用示例

在技能目录运行，Python 3.10+，仅使用标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input scenario.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 json。
演示第 2 期累计损失 312.00 恰达限额，第 3 期超限，严格模式返回 2。
以下为 scenario.json 全文，严格模式返回 0。

```json
{
  "periods": 2,
  "exposures": {"A": "100", "B": 0},
  "transition": {
    "A": {"A": 0, "B": 1, "D": 0},
    "B": {"A": 0, "B": 0.75, "D": 0.25},
    "D": {"A": 0, "B": 0, "D": 1}
  },
  "recovery": {"A": "0.8", "B": "0.4"},
  "loss_limit": 15
}
```

第 1 期全部转入 B。第 2 期 B 剩余 75.00，新增违约 25.00，回收 10.00，累计损失 15.00，触发 WARNING。

## 输入约定

UTF-8 JSON 对象，允许 BOM。拒绝重复键、多余字段和缺失必填项。键名和字符串值均不得含 C0、DEL 或 C1 控制字符。
数值用 JSON 数字或普通十进制字符串（可带负号，整数 1–30 位，可选小数 1–18 位，均为 ASCII 数字）。
只允许非负有限值，负零归零。拒绝布尔值、科学计数法、空白和百分号。

|字段|约束|
|---|---|
|periods|1–120 的整数值，允许 2.0|
|exposures|存续等级 → 期初敞口，1–50 个等级，零余额也需列出|
|transition|来源等级 → 目标等级 → 概率，每行和每列均须覆盖全部存续等级及 D|
|recovery|全部且仅存续等级 → 回收比例|
|loss_limit|可选，非负累计损失金额，单位同敞口，省略则不检查|

等级区分大小写，匹配 `[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_+-]{0,31}`，D 专用于违约。
期数、等级数量及数值位数上限是计算容量约束。

## 规则与边界

|条件|处理|
|---|---|
|概率或回收比例 < 0 或 > 1，等级不全|输入错误，0 和 1 均合法|
|任一行概率和 < 1 或 > 1|CRITICAL / ROW_SUM，精确等于 1 才通过|
|D 到 D 不等于 1 或 D 到存续等级非零|CRITICAL / DEFAULT_NOT_ABSORBING|
|累计损失 < 拟议限额|无提示|
|累计损失 = 拟议限额|WARNING / LOSS_AT|
|累计损失 > 拟议限额|CRITICAL / LOSS_OVER|

矩阵冲突停止推演。每期用期初存续行向量乘存续子矩阵得到期末分级余额。
各来源期初余额乘该行 D 概率得到新增违约，分别乘当期来源等级回收率后汇总回收。
当期损失为新增违约减回收，仅累计一次。违约余额不再参与迁徙。
逐期用未舍入累计值比较限额，超限后继续推演。不模拟新增授信、折现、延迟回收或已违约期初存量。

## 输出

JSON 顶层含 title（标题）、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（人工复核声明）、
periods（整数期数）、initial_total（期初合计）、loss_limit（十进制字符串或 null）、
alerts（提示数组）和 timeline（逐期数组，矩阵冲突时为空）。

- JSON 和 Markdown 均保留 loss_limit 的原始小数位数，包括无符号零。输入 `0.00` 和 `15.00` 时，
  JSON 分别输出 `"0.00"` 和 `"15.00"`。负零统一输出 `"0"`。省略限额时，JSON 输出 null，Markdown 显示“未设置”。
- alerts 每项含 level、code、message，矩阵冲突另含 grade，限额提示另含整数 period。
- timeline 每项含 period（从 1 开始的整数）、balances（等级 → 期末余额）、surviving（存续合计）、
  new_defaults（新增违约）、recovered（回收）、loss（当期损失）、cumulative_loss（累计损失）。
- 计算金额独立按 ROUND_HALF_UP 保留两位，JSON 中为字符串，展示值相加可能有尾差。md 输出中文风险提示及逐期表。
- 输入或参数错误写入标准错误并返回 1。正常输出返回 0，启用 `--strict-exit` 且存在 CRITICAL 时返回 2。

## 资源索引

- `engine.py` 提供命令行、校验、推演和报告。
- `test_engine.py` 覆盖数值边界、迁徙逻辑、文档示例及命令行。
