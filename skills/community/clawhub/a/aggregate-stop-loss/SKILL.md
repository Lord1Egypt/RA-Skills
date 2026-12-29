---
name: aggregate-stop-loss
display_name: "团险年度累计止损赔付测算"
version: "1.0.0"
description: "Estimate annual payouts from capped member claims and member-month exposure. Flag duplicate claim IDs."
description_zh: "按成员年度自留额、参保人月和年度限额测算团险累计止损赔付，核查重复赔案。"
---
# 团险年度累计止损赔付测算

用于单个保单年度的团险赔款复核与止损情景测算。所有保单参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须人工复核，不能作为最终审计或赔付结论。

## 使用示例

在仓库根目录运行。将下方示例保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入返回 0。启用 `--strict-exit` 且出现 CRITICAL 时返回 2，仍输出报告。
参数或输入无效时错误写入标准错误，返回 1。`-h` 或 `--help` 显示帮助。

```json
{
  "member_retention": "1000",
  "monthly_lives": [10,10,10,10,10,10,11,11,11,11,11,11],
  "attachment_rate": "10",
  "limit": "300",
  "claims": [
    {"claim_id":"C1","member_id":"A","amount":800},
    {"claim_id":"C2","member_id":"A","amount":"450"},
    {"claim_id":"C3","member_id":"B","amount":500}
  ]
}
```

示例返回 0。126 人月对应起赔点 1260.00 元，成员 A 自留 1000.00 元，
B 自留 500.00 元，合计 1500.00 元，超额及测算赔付均为 240.00 元。
内置演示另含重复赔案 C3，去重后测算赔付 20000.00 元，严格模式返回 2。

## JSON 输入

根对象及赔案对象的字段均必填，拒绝额外字段和重复键。

|字段|类型与约束|
|---|---|
|member_retention|每人年度自留上限，元|
|monthly_lives|按保单月先后填写的 12 个非负整数人数，允许整数值小数|
|attachment_rate|起赔费率，元/人月|
|limit|年度赔付上限，元|
|claims|赔案对象数组，可空。无同号内容冲突时，出险成员数不得超过累计人月数|
|claims[].claim_id|年度内唯一赔案编号|
|claims[].member_id|成员编号，同一成员可有多笔赔案|
|claims[].amount|本笔纳入测算的赔款，元|

编号为 1 至 64 位字符串，只允许 ASCII 字母、数字、下划线和短横线，区分大小写。
数值接受非负 JSON 数字或十进制字符串，整数部分 1 至 30 位，若有小数则 1 至 12 位。
负零归零。拒绝空白、正号、布尔值、科学计数法和非有限数。

## 规则与边界

按 claim_id 全串匹配，后续每条与首条比较。成员及金额数值均一致时仅计首条，
否则暂停赔款测算。两种情形均触发 CRITICAL。不同编号即使内容相同也分别计入。

|步骤|小于边界|等于边界|大于边界|
|---|---|---|---|
|成员年度赔款与自留上限比较|取赔款|取上限|取上限|
|自留合计与起赔点比较|超额为零|超额为零|超额为两者之差|
|超额与年度限额比较|赔付取超额|取限额|取限额|

起赔点为十二个月人数之和乘以起赔费率。全程使用 Decimal，计算中途不舍入。
仅输出金额按 ROUND_HALF_UP 保留两位小数，逐项显示值之和可能与合计有尾差。
输入须已核定同一年度、币种及赔案范围。工具无法核实参保资格、月份顺序或跨年归属。

## JSON 输出

|字段|内容|
|---|---|
|policy / disclaimer|拟议参数标识字符串与人工复核声明字符串|
|parameters|对象，含 member_retention、attachment_rate、limit 三个十进制字符串，保留输入精度，零统一为 "0"|
|member_months / attachment|累计人月整数字符串、年度起赔点金额字符串|
|members|按编号升序的对象数组，每项含 member_id 字符串、gross 年度赔款和 retained 自留赔款金额字符串|
|retained_total / excess / payout|自留合计、正超额、测算赔付金额字符串|
|alerts|数组，无异常时为空。每项含 level（CRITICAL）、code、claim_id 三个字符串及 row（从 1 起的赔案序号，整数）|

code 为 DUPLICATE_CLAIM（同号同内容）或 CLAIM_CONFLICT（同号内容冲突）。
出现后者时 members、retained_total、excess、payout 均为 null，仍报告人月及起赔点。

## 资源索引

- `engine.py` 命令行入口、演示、校验、计算与报告。
- `test_engine.py` 边界、冲突、输入与命令行回归测试。
