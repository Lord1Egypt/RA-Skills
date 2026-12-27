---
name: agency-fee-cashflow-calc
display_name: "招投标代理费与现金流保函测算"
display_name_en: "Bid Agency Fee, Cashflow & Bond Calculator"
version: 1.0.0
author: 山巅打盹的云朵
description: "当用户需要按计价格〔2002〕1980号分段累进计算招标代理服务费（含下浮与保底）、核算项目硬件/驻场毛净利、测算分期回款峰值资金缺口，或对比现金保证金与电子保函占资成本时使用。纯本地Decimal精确核算。"
description_zh: "面向政企售前、投标经理与财务核算人员，精确计算货物/服务/工程7档累进代理服务费、项目毛净利、分期回款峰值垫资缺口，并量化对比现金保证金与电子保函融资成本。"
description_en: "Calculate 7-bracket progressive bidding agency fees, project gross/net margin, multi-milestone peak working capital exposure, and cash deposit vs electronic guarantee bond financing costs with exact Decimal precision."
examples_zh:
- "中标服务类项目金额480万元，代理费按1980号文打7折保底5000元，按70%/30%分期回款，请测算代理费、净利率和峰值垫资额。"
- "帮我对比10%现金履约保证金和年化1.8%电子保函的资金成本，看看这个12期回款项目会不会出现负现金流。"
examples_en:
- "Calculate discounted progressive agency fee, net margin, and peak cashflow gap for a 4.8M CNY service bid with 70/30 milestones."
- "Compare a 10% cash performance deposit against an electronic guarantee bond for this 12-installment project."
---

# 招投标代理服务费累进计算、分期回款现金流与保函占资成本核算器

技能编号 `07_agency_fee_cashflow_calc`，适用 Python 3.10+，仅用标准库。离线读取脱敏 JSON，报告输出至标准输出。所有项目参数均标记为拟议 / PENDING_POLICY_PARAM。

## 触发场景

- 按货物、服务或工程分段复核七折代理费、保底价及平台费。
- 结合硬件 BOM、专线、驻场、质保支出检查 70/30、85/15 或跨年收款的最大垫资月份。
- 比较现金履约保证金与电子保函，或评估预付款担保，识别保本和亏损情形。

## 运行

在仓库根目录执行，输入文件由调用方指定。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json
```

`--demo` 与 `--input` 二选一，默认 Markdown。普通模式有报告即返回 0。严格模式无风险或仅 WARNING 返回 0，任一方案出现 CRITICAL 或数值冲突返回 2。参数、文件、JSON 或字段错误返回 1，错误写入标准错误。

## 输入结构

以下为拟议的 70% 首付加 12 期尾款算例。第 1 期扣款 500 元。

```json
{
  "price": "1240000.00",
  "category": "goods",
  "discount_pct": 70,
  "floor": 5000,
  "platform": 1000,
  "costs": [
    {"kind":"hardware","month":0,"amount":850000},
    {"kind":"lines","month":1,"count":12,"amount":7000},
    {"kind":"staff","month":1,"count":12,"amount":20000},
    {"kind":"warranty","month":12,"amount":40000}
  ],
  "payments": [
    {"month":1,"pct":70},
    {"month":2,"pct":30,"count":12,"deductions":[500,0,0,0,0,0,0,0,0,0,0,0]}
  ],
  "guarantee": {"kind":"performance","pct":10,"months":36,"cash_pct":5,"bond_pct":1}
}
```

拒绝重复字段、未知字段、布尔值及非有限数。金额和百分数接受十进制字符串或 JSON 数字。人民币金额为 0 至 10¹⁵ 元，最多两位小数。百分数取 0 至 100，最多六位小数，70 表示七折。月份和期数必须用 JSON 整数。

|字段|必填与含义|
|---|---|
|price / category|必填，报价大于零。类别选 goods 货物、services 服务、engineering 工程|
|discount_pct / floor / platform|可选，实收百分数默认 100，最低代理费及固定平台费默认 0|
|costs|必填，1 至 1000 项。每项必填 kind、month、amount。kind 为 hardware、lines、staff、warranty、other。amount 为该项每月合计，可分别列出多种硬件|
|payments|必填，1 至 1000 项。每项必填 month 和正数 pct，表示整个节点占报价的百分比。可选 deductions 为逐期永久扣款金额数组，长度等于 count，默认全零|
|month / count|首个实际收支月为 month，签约月为 0。可选 count 默认 1，按月连续发生，期数至少 1，末月不超过 600。同月多项相加|
|guarantee|可选，省略按零担保额测算。提供时五字段均必填。kind 为 performance 履约或 advance 预付款，pct 为担保额占报价比例，months 为 1 至 600 个月，cash_pct、bond_pct 为资金和保函年费率百分数|

85/15 可填两个单期付款节点。按年续签时，可对各拟议期限分别运行，例如首年单独测算，再将三年总价与逐年成本、付款月份一起输入。三年等额近似可用第 0、12、24 月分别收 33.33%、33.33%、33.34%。合并测算按总价计一次代理费与担保，逐年重新计费时应分合同运行。

## 确定性规则与边界

计价格〔2002〕1980号历史附表用于情景测算，各段仅对超过下限且不超过上限的金额计费。

|金额段（万元）|货物 %|服务 %|工程 %|
|---|---:|---:|---:|
|0 至 100|1.5|1.5|1|
|100 至 500|1.1|0.8|0.7|
|500 至 1000|0.8|0.45|0.55|
|1000 至 5000|0.5|0.25|0.35|
|5000 至 10000|0.25|0.1|0.2|
|10000 至 100000|0.05|0.05|0.05|
|超过 100000|0.01|0.01|0.01|

金额用 Decimal，按 ROUND_HALF_UP 到分，利润率保留两位百分数。每段保留精确值，汇总后直接乘实收比例再舍入。示例中货物代理费为 (15000 + 2640) × 70% = 12348 元。

|判断或计算|结果|
|---|---|
|折后金额低于保底 / 等于或高于保底|取保底 / 取折后金额，再加平台费，第 0 月支付|
|付款比例合计小于或大于 100% / 等于 100%|CRITICAL 冲突 / 正常测算|
|每期扣款大于应付款 / 等于 / 小于|CRITICAL 冲突 / 净收零 / 收差额，末期不返还历史扣款|
|净利润小于零 / 等于零 / 大于零|CRITICAL 亏损 / CRITICAL 保本 / 无利润告警|
|最低累计余额小于零 / 非负|WARNING，峰值为缺口绝对值，并列取最早月 / 峰值零，月份 null|

- 按输入顺序计算累计应收额并舍入，相邻差额为节点金额。前几期按等分金额舍入，末期结清余款。若会产生负尾款，改用逐期累计应收舍入后作差。
- 担保本金为报价乘担保比例。两种费用均为本金 × 对应年费率 × 月数 ÷ 12。现金第 0 月缴存、期满全退，资金机会成本仅计入利润。电子保函假设无押金，费用第 0 月付清。节省额为现金成本减保函费，负值表示保函更贵。
- 从零余额开始逐月累加净回款、退款，扣除直接成本、费用与缴存。毛利为净回款减全部成本项。净利润再扣代理费、平台费及本方案担保成本。两项利润率均以净回款为分母，分母为零返回 null。保本净回款按当前报价锁定费用后计算。

## JSON 输出结构

金额和比例均为字符串，分段费用保留未舍入值。月份为整数。顶层字段如下。

|字段|内容|
|---|---|
|skill_id / policy / price / category / payment_pct|技能编号、拟议标记、报价、类别、付款比例合计|
|agency|bands 数组含 base、rate_pct、exact_fee。standard、discount_pct、discounted、floor、payable、platform、total 分别为基准、实收比例、折后、保底、代理实付、平台费、合计|
|costs|按五类 kind 汇总的金额对象|
|guarantee|kind、principal、months、cash_cost、bond_cost、savings 分别记录类型、本金、期限、现金成本、保函费、节省额|
|alerts|数组，每条含 level、code、message。风险码为 FUNDING_GAP、BREAK_EVEN、NEGATIVE_MARGIN、PAYMENT_CONFLICT、DEDUCTION_CONFLICT|
|revenue / deductions / direct / gross / gross_pct|净回款、累计扣减、直接成本、毛利、毛利率|
|cash / bond|两方案各含 profit、margin_pct、break_even_revenue、peak、worst_month、closing、months，即净利润、净利率、保本净回款、垫资峰值、最大缺口月、期末余额、逐月数组|
|方案内 months[]|month、receipt、cost、fees、deposit、refund、net、balance 依次为月份、净回款、成本、费用、缴存、退还、当月净流量、累计余额|

出现付款比例或扣款冲突时，仅输出至 alerts 所列基础字段，不生成利润和现金流。

## 使用限制

历史费率适用性、付款时间、扣款基数、续约及保函条件须依据具体文件确认。模型不预测续签，不推算工作日或月内先后顺序，不计复利、一般垫资借款利息及未录入的税费。税费等可通过 other 显式列入。保本净回款不包含变更报价后的重新计费。
