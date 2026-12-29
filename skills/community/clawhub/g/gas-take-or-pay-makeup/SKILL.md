---
name: gas-take-or-pay-makeup
display_name: "天然气照付不议与补提权结转"
version: "1.0.0"
description: "Settle annual gas minima, redeem make-up credits by expiry and carry balances forward."
description_zh: "按年度核对天然气最低提取量、欠提权利、超提抵扣与应付金额。"
---
# 天然气照付不议与补提权结转

适用于天然气年度对账、补提到期排查和结转复核。仅作合同结算辅助工具，不构成最终审计或结算依据。
最低量、单价、有效期和预警分级均为**拟议 / PENDING_POLICY_PARAM**，须按合同复核。

## 使用示例

在技能目录执行，以下 JSON 可保存为 input.json。

```json
{
  "credits": [{"vintage": 2023, "last_valid_year": 2025, "volume": "12.5"}],
  "years": [
    {"year": 2024, "minimum": 100, "delivered": 90, "price": "2.35", "last_valid_year": 2026},
    {"year": 2025, "minimum": 100, "delivered": 115, "price": "2.40"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例首年新增 10，次年依次抵扣 12.5 和 2.5，结转 7.5，合计 475.00 元，仅 WARNING。
脱敏内置演示另含过期损失，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一。用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认 json。成功返回 0，指定 `--strict-exit` 且出现 CRITICAL 时返回 2，仍输出报告。
- 参数或输入无效返回 1，错误写入标准错误流。

## JSON 输入

UTF-8 对象，拒绝重复键、缺项和多余字段。全程使用一致的气量单位，单价为元每单位。
数值接受普通十进制数字或数字字符串，非负，整数部分最多 40 位、小数最多 20 位。
拒绝布尔值、指数、非有限值、空白和控制字符。年份为 1 至 9999 的整数值。

|字段|要求|
|---|---|
|years|非空数组，按 year 严格递增。跳年只处理列出的年度，不推算缺年交付|
|years[].year / minimum / delivered / price|必填，结算年、最低量 M、实际交付 D、当年单价|
|years[].last_valid_year|欠提必填，其他年可省略。提供时须晚于该年|
|credits|必填期初数组，可为空。每条必填 vintage、last_valid_year、volume|
|vintage / last_valid_year / volume|唯一来源年、末效年、余额。来源年早于首个结算年及末效年，零余额忽略|

## 规则与边界

|条件|处理|
|---|---|
|末效年 < 结算年|先移除过期正余额，每个发生损失的结算年报 CRITICAL / EXPIRED|
|末效年 ≥ 结算年|可用，按末效年升序，同期按来源年升序|
|D < M|按 M 计费，新增 M−D 供未来年度使用，报 WARNING / SHORTFALL|
|D = M|按 M 计费，无新增或抵扣|
|D > M|抵扣量为超提量与可用余额的较小值，按 D 减抵扣量计费|

期末余额等于期初减过期、减抵扣、加新增。末效年当年未用余额在下一次越过末效年时移除。
年度金额为单价 × (max(M,D) − 抵扣量)，Decimal ROUND_HALF_UP 到分后汇总，气量不舍入。
不处理税费、价差追补、跨合同调剂或自动展期。

## JSON 输出

- 根对象含 policy（拟议标记）、disclaimer（辅助声明）、years、credits、alerts、total_amount（合计元）。
- years 每项含 year、minimum、delivered、price、last_valid_year（未提供为 null）、
  opening（过期前余额）、expired（过期明细）、used（抵扣明细）、redeemed（抵扣合计）、
  issued（新增）、closing（期末）、billed（计费量）、amount（当年元）。
- expired、used 和最终 credits 均为按使用优先级排列的数组，元素含 vintage、last_valid_year、volume。
  最终 credits 可作后续期间期初输入。
- alerts 为数组，每项含 year、level、code、message（中文提示），无预警时为空。
- 年份输出整数，气量与单价输出去尾零十进制字符串，金额输出两位小数字符串。
  Markdown 展示年度结算、补提权明细和风险提示。

## 资源索引

- `engine.py` 提供 CLI、内置演示及报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
- `SKILL.md` 说明输入、规则及示例。
