---
name: health-claim-crossover
display_name: "医疗双重保障次级赔付核算"
version: "1.0.0"
description: "Reconcile secondary benefits and patient balances and flag primary payments above the combined ceiling."
description_zh: "根据账单、主赔、次级独立待遇和合并限额逐笔核算次赔与患者余额。"
---
# 医疗双重保障次级赔付核算

适用于主赔已结算、次级独立待遇已测算的双重保障对账。仅供辅助核算，不作为最终审核、理赔决定或收费依据。
独立待遇和合并限额均标记为 **拟议 / PENDING_POLICY_PARAM**，须按实际保障条款人工核实。
逐笔独立计算，不共享额度，不推断免赔额、核销额或实际应收款。

## 使用示例

在仓库根目录运行。将以下内容保存为 UTF-8 文件 `claims.json`。

```json
{
  "claims": [
    {
      "claim_id": "A",
      "billed_charges": "1200.00",
      "primary_payment": 750,
      "standalone_benefit": 350,
      "combined_ceiling": 1000
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input claims.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例未付 450.00 元，剩余限额 250.00 元，次赔 250.00 元，患者余额 200.00 元，无超限。
演示另含 B，主赔超限 50.00 元，次赔 0.00 元，患者余额 150.00 元。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。可用 `-h` 或 `--help` 查看帮助。
- 成功输出报告返回 0。启用 `--strict-exit` 且有 CRITICAL 时仍输出报告并返回 2。参数或输入错误写入标准错误，返回 1，整批无报告。

## JSON 输入

根对象仅含非空数组 `claims`。每项为对象，以下字段全部必填，不接受额外字段或重复键。

|字段|含义|
|---|---|
|claim_id|批内唯一的脱敏编号，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或连字符|
|billed_charges|账单金额|
|primary_payment|已结算主赔|
|standalone_benefit|次级保障独立计算的待遇金额|
|combined_ceiling|两项保障合计允许赔付的上限|

金额单位为元，接受非负 JSON 数字或十进制字符串。字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，负零按零处理。
拒绝布尔值、含空白的金额字符串、非有限数以及数字或字符串形式的科学计数法。编号和金额字符串均禁止 C0、DEL 和 C1 控制字符，包括 JSON 转义解码后出现的控制字符。

原值为负或原始主赔高于账单即拒绝。随后各输入以 Decimal 按 ROUND_HALF_UP 舍入到分，再比较限额并结算。
逐笔按金额大小调整计算精度和指数上限，为舍入进位预留一位。支持超过 Decimal 默认指数上限的普通十进制金额，实际规模受 Python Decimal 实现和可用内存限制。

## 核算规则与 JSON 输出

根对象含字符串 `title`、`policy`、`disclaimer`（标题、参数标记、辅助声明），以及数组 `claims` 和 `alerts`。
`claims` 按原顺序保留上述五字段并增加下表字段。全部输出金额为固定两位小数字符串。

|字段|计算方式|
|---|---|
|unpaid_charges|账单 − 主赔|
|remaining_ceiling|max(0, 合并限额 − 主赔)|
|secondary_payment|min(主赔后未付, 次级独立待遇, 剩余限额)|
|patient_balance|主赔后未付 − 次赔|
|excess_primary|max(0, 主赔 − 合并限额)|

|主赔与合并限额|次赔|复核|
|---|---|---|
|低于|三项取最小值|无|
|等于|零|无|
|高于|零，保留主赔原入账金额|CRITICAL|

每笔账单等于主赔、次赔及患者余额之和。超限差额仅供复核，不重复扣款。
`alerts` 无异常时为 `[]`，每笔超限产生一项，包含 `claim_id`、`level`（CRITICAL）、`code`（PRIMARY_ABOVE_CEILING）、`message`（中文提示）。
Markdown 在逐笔核算表和复核提示中均用行内代码显示编号，保留 `__A__` 等编号的下划线。JSON 中编号保持原值。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库离线 CLI。
- `test_engine.py` 覆盖金额边界、输入校验、文档示例和两种报告格式，在同一进程内验证命令行入口的退出码。
