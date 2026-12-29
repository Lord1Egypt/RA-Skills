---
name: asset-retirement-unwind
display_name: "弃置义务折现与重估"
version: "1.0.0"
description: "Discount one future removal payment, unwind one year and isolate the revision."
description_zh: "按年复利折现弃置支出，区分一年利息展开与年末重估调整。"
---
# 弃置义务折现与重估

适用于单笔未来拆除或复原支出的年度复核。仅供辅助测算，不构成最终审计结论或入账依据。
项目假设及未确认阈值均为拟议 / PENDING_POLICY_PARAM。工具不自动选取利率或验证政策。

## 使用示例

在仓库根目录运行，以下输入保存为 UTF-8 的 input.json。

```json
{
  "assets": [
    {
      "id": "拆除-A",
      "cost": 121000,
      "rate": "0.10",
      "years": 2,
      "revised_cost": 126000,
      "revised_rate": 0.05,
      "revised_years": 1
    }
  ]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例输入的五项金额依次为 100000.00、10000.00、110000.00、120000.00、10000.00 元，无预警。
演示另含一条同时触发两项严重风险的记录。

--demo 与 --input 文件路径必选其一。--format 可选 json（默认）或 md。
成功返回 0，加 --strict-exit 时若存在 CRITICAL 则返回 2 并保留报告。
输入或参数错误返回 1，错误写入标准错误。-h 或 --help 查看帮助。

## JSON 输入

根对象仅含 assets 数组，1 至 1000 项。每项必须且只能提供下列字段，拒绝重复键。

|字段|含义|
|---|---|
|id|唯一字符串，1 至 64 个 Unicode 字母、数字、下划线、点或短横线，区分大小写|
|cost、revised_cost|期初预计及年末修订的未来支出（元），均非负|
|rate、revised_rate|期初及年末修订的年有效利率，0.05 表示 5%|
|years、revised_years|分别从期初和一年后重估时点算起的剩余整年数，技术范围为 -200 至 200|

数值可为 JSON 数字或十进制字符串，可带前导负号，整数部分 1 至 30 位，可选小数部分 1 至 12 位。
仅接受 ASCII 数字，拒绝空白、指数、非有限数、布尔值及控制字符。负零归零。

## 规则与边界

|检查|小于界值|等于界值|大于界值|
|---|---|---|---|
|两项年限与 0|EXPIRED_HORIZON|EXPIRED_HORIZON|可计算|
|两项利率与 -1|INVALID_RATE|INVALID_RATE|可计算，包括负利率|
|两项支出与 0|输入错误|可计算|可计算|

先校验格式及技术范围。每个风险字段独立产生 CRITICAL，该项五个结果均为 null，其他记录正常计算。
修订可延期或提前，revised_years 已扣除经过的一年，不再减一。未修订时自行填入原成本、原利率及原期限减一。
不处理期内结算、分期支出、非整年折现、税务或分录。

## JSON 输出

根对象包含 title（标题）、policy（参数状态）、disclaimer（辅助声明）、rows（按输入顺序）、
alerts（无风险时为空数组）。每条告警含 id、level（CRITICAL）、field（输入字段）、code（见边界表）。
rows 每项回显七个输入字段，数值为去除无意义小数尾零的字符串，另含以下结果。

|字段|公式|
|---|---|
|opening_pv|cost / (1 + rate) ^ years|
|unwind|opening_pv × rate|
|before_revision|opening_pv + unwind|
|revised_pv|revised_cost / (1 + revised_rate) ^ revised_years|
|adjustment|revised_pv − before_revision，正值增加义务|

公式使用未舍入值。各金额独立按 ROUND_HALF_UP 保留两位小数字符串，展示值相加可能有分位尾差。
Markdown 报告列出编号、五项金额及告警，暂停测算的金额显示为破折号。

## 资源索引

- engine.py 提供 Python 3.10+ 标准库命令行工具。
- test_engine.py 提供计算、输入、文档样例和命令行测试。
