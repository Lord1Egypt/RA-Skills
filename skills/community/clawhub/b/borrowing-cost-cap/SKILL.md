---
name: borrowing-cost-cap
display_name: "在建资产借款费用资本化"
version: "1.0.0"
description: "Estimate eligible borrowing costs from dated spending and suspension intervals, capped at incurred costs."
description_zh: "按支出日期、暂停区间和专门借款余额测算资本化金额，提示重叠与封顶。"
---
# 在建资产借款费用资本化

适用于单项资产、单个核算期的利息测算与复核。仅作辅助测算，须人工复核，不构成最终审计结论。
参数和未确认阈值均为拟议 / PENDING_POLICY_PARAM。使用者须先确认资本化起止日、暂停资格、利率和成本范围。

## 使用示例

在仓库根目录运行，第三条命令使用下方内容保存的 input.json。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 退出 2，只有 WARNING 或无预警仍退出 0。
参数或输入错误写入标准错误并退出 1。演示包含暂停重叠及封顶，第二条退出 2。

```json
{
  "period_start": "2026-04-01",
  "period_end": "2026-04-10",
  "specific_debt": "10000",
  "net_interest": "100",
  "general_rate_pct": "10",
  "incurred_costs": "150",
  "spends": [
    {"id": "A", "date": "2026-04-01", "amount": "10000"},
    {"id": "B", "date": "2026-04-03", "amount": "36500"}
  ],
  "suspensions": [
    {"id": "P", "start": "2026-04-03", "end": "2026-04-04"}
  ]
}
```

示例有效 8 天，B 计 6 天，超额权重 219000.00 元·天。专门利息 80.00 元，一般利息 60.00 元，资本化 140.00 元，无预警。

## JSON 输入

UTF-8 对象，允许 BOM。示例列出全部字段，均必填，禁止重复键或额外字段。

|字段|类型与含义|
|---|---|
|period_start / period_end|核算期首日、末日，含两端，允许同日|
|specific_debt|固定专门借款本金，期初全部可用，按支出顺序占用|
|net_interest|全期专门借款净利息，含暂停期，按日均匀分摊。本金为零时须为零|
|general_rate_pct|一般借款年利率百分数，0 至 100，10 表示 10%|
|incurred_costs|本期实际发生借款费用总额，作为上限|
|spends|按 date 非降序的对象数组，每项含 id、date、正数 amount|
|suspensions|按 start 非降序的对象数组，每项含 id、start、end，含两端|

- 金额单位元。数值可用 JSON 数字或十进制字符串，非负，整数部分最多 30 位，小数最多 12 位。
  接受负零，拒绝布尔值、指数、非有限值、空白和加号。
- 两数组各允许 0 至 10000 条。id 为全局唯一字符串，限 1 至 64 个 Unicode 字母、数字、下划线、点或短横线。
- 日期为 YYYY-MM-DD 字符串，全部须在核算期内，区间不可倒置。缺少日期键、空串或 null 报 MISSING_DATE。
- 空支出数组的一般利息为零。专门利息以用户给定核算期为准，独立于首笔支出日期。

## 计算及边界

|条件|处理|
|---|---|
|本笔支出小于、等于、超过剩余专门本金|分别部分占用、刚好用尽、仅超出部分计入一般借款|
|暂停相邻但无共同日期|分别扣减，无预警|
|暂停共享至少一天|CRITICAL / OVERLAPPING_PAUSES，按并集试算，须复核|
|支付日在暂停期内|从复工日开始计权，未复工则为零|
|全期暂停|两类利息均为零|
|未舍入合计小于、等于、超过发生额|前两者照计，超过时封顶并报 WARNING / COST_CAP|

超额权重为逐笔新增超额乘支付日至期末有效天数之和。一般利息为超额权重 × 年利率百分数 ÷ 100 ÷ 365，闰年亦同。
专门利息为全期净利息 × 有效天数 ÷ 核算天数。取两者之和与发生额的较小值。
内部用 Decimal，输出按 ROUND_HALF_UP 独立保留两位，展示分项相加可能出现尾差。
不推断停工原因，不处理还款、变动利率或跨期余额结转。

## JSON 输出

|字段|类型与含义|
|---|---|
|title / policy / disclaimer|字符串，标题、拟议标记、辅助工具声明|
|period_start / period_end|日期字符串|
|period_days / suspended_days / eligible_days|整数，总天数、去重暂停天数、有效天数|
|details|按输入顺序的支出明细数组|
|details[].id / date|支出编号和日期字符串|
|details[].amount / excess / excess_days|支出、新增超额、该笔超额权重（元·天）|
|details[].eligible_days|整数，该笔有效天数|
|excess_days|超额权重合计（元·天）|
|specific_interest / general_interest|有效专门利息、一般利息|
|uncapped / incurred_costs / capitalized|封顶前合计、实际发生额、封顶后资本化金额|
|alerts|对象数组，无预警为空。每项含字符串 level、code、message，分别为级别、代码和说明|

金额和权重均为两位小数字符串。Markdown 提供同一测算的中文报告。

## 资源索引

- `engine.py` 提供命令行、计算和报告。
- `test_engine.py` 验证边界、示例、输入与退出码。
