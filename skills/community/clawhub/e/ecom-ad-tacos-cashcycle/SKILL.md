---
name: ecom-ad-tacos-cashcycle
display_name: "跨境电商广告 ACoS/TACoS、盈亏平衡 CPC 上限与备货现金周转周期（CCC）测算器"
version: "1.0.0"
description: "Check CPC bids, ACoS, TACoS, working capital and promotional restock risk per SKU."
description_zh: "按 SKU 计算广告保本出价、现金周转天数及促销补货缺口。"
---
# 跨境电商广告与备货周转

适用于调价前复核、平台延迟回款评估及旺季补货压力测试。仅辅助测算，非最终审计结论。
所有风险阈值（含默认及自定义上限、保本线与缺口零界）均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

Python 3.10+，仅标准库。在技能目录运行，以下 JSON 对应 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
输入或参数错误返回 1，错误写入 stderr。成功默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，
仅 WARNING 或无告警仍返回 0。演示含正常、警告、严重三条记录。

```json
{
  "tacos_cap_pct": 12,
  "items": [{
    "sku": "SKU-A",
    "selling_price": 50, "conversion_rate_pct": 10, "pre_ad_margin_pct": 30,
    "bid_cpc": "1.2", "ad_spend": 240, "ad_revenue": 1000, "total_revenue": 3000,
    "transit_days": 20, "dwell_days": 15, "dso_days": 10, "dpo_days": 15,
    "lead_days": 5, "on_hand": 500, "daily_units": 10, "promo_multiplier": 2,
    "reorder_units": 600, "unit_cost": 18, "available_cash": 12000, "promo_budget": 1000
  }]
}
```

示例无告警，保本 CPC 上限为 1.5，ACoS 为 24%，TACoS 为 8%，自然光环比为 2。
CCC 为 30 天，标准净占资 100000 美元。库存覆盖和到货均为 25 天，现金缺口为 0。
仅将 bid_cpc 改为 1.50000001 即触发 CRITICAL CPC_BURN。

## 输入契约

UTF-8 JSON 对象，可带 BOM，拒绝重复键和未知字段。顶层 items 必填，含 1 至 1000 个对象，
每个对象下表字段全部必填。顶层 tacos_cap_pct 可选，默认 12。金额统一美元。
数值接受普通十进制 JSON 数字或数字字符串，非负，整数部分最多 18 位，小数最多 8 位。
允许负零，拒绝布尔、科学计数法（含数字字符串）、非有限数和空白字符串。
字段名和字符串值不得含 C0、DEL 或 C1 控制字符，即使使用 JSON 转义也会拒绝。
所有 _pct 字段范围 0 至 100，10 表示 10%。

|字段|业务口径|
|---|---|
|sku|区分大小写的唯一标识，1 至 64 个英文字母、数字、下划线或短横线|
|selling_price, conversion_rate_pct, pre_ad_margin_pct|正售价、点击转化率、广告前贡献毛利率|
|bid_cpc, ad_spend|每次点击出价、观察期广告花费|
|ad_revenue, total_revenue|同一期间广告归因收入、自然加广告总收入，前者不得超过后者|
|transit_days, dwell_days|海运或空运在途天数、仓内停留天数|
|dso_days, dpo_days|平台回款含留存天数、供应商账期天数|
|lead_days, on_hand|发运前备货天数、当前可售整数件数|
|daily_units, promo_multiplier|正日均需求件数、全等待期促销倍数（至少 1）|
|reorder_units, unit_cost|本次下单正整数件数、正单位采购成本|
|available_cash, promo_budget|付款日分配给本 SKU 的可用现金（扣除其他收支后）、尚需预留的促销预算|

## 输出及计算

JSON 顶层 title、policy、disclaimer 为文本，tacos_cap_pct 为生效上限，
results 为按输入顺序排列的结果数组，alerts 为告警数组（无风险时为空）。
每条告警含 sku、level、code、message 四个字符串。
Markdown 依次输出风险提示、广告保本、现金周转、促销补货四张表。
风险提示表按 alerts 顺序逐条列出 SKU、级别、代码、说明。无告警时保留表头和一行提示，
前三列留空，说明列的内容为 `无预警。`
结果数值为十进制字符串，去尾零，负零归零。除数为零的比率返回 null，Markdown 显示 —。
Decimal 精度 128，ROUND_HALF_UP，判定使用未舍入量。每条 results 字段如下。

|字段|定义|
|---|---|
|sku, bid_cpc|标识与出价|
|break_even_acos_pct|广告前贡献毛利率百分数|
|break_even_cpc|售价 × 转化率 × 广告前贡献毛利率，两项百分数各除以 100，表示保本最高出价|
|acos_pct, tacos_pct|花费分别除以广告归因收入、总收入再乘 100，最多 8 位小数|
|organic_halo_ratio|（总收入 − 广告归因收入）÷ 广告归因收入，倍数，最多 8 位小数|
|dio_days, dso_days, dpo_days|在途加仓内天数、回款天数、供应商账期|
|ccc_days, capital_per_100k|DIO + DSO − DPO，及 CCC × 100000 ÷ 30 美元（四舍五入到分，负值表示净资金释放）|
|arrival_days, promo_daily_units|备货加在途天数、日均需求乘促销倍数|
|cover_days, gap_days|现货与缺货量分别除以促销日需求，最多 8 位小数|
|shortage_units|促销日需求 × 到货天数 − 现货，最低为零，按期望件数保留小数|
|reorder_payment, cash_deficit|订货件数 × 单位成本，及货款 + 促销预算 − 可用现金，缺口最低为零|

## 判定边界

|比较量|小于或等于界限|大于界限|
|---|---|---|
|出价与保本 CPC 上限|无此告警|CRITICAL CPC_BURN|
|总收入为正时 TACoS 与上限|无此告警|CRITICAL TACOS_BURN|
|总收入为零时花费与零|无此告警|CRITICAL NO_SALES|
|花费与广告归因收入 × 毛利率|无此告警|WARNING AD_LOSS|
|到货前需求与现货|无此告警|CRITICAL STOCKOUT|
|货款加促销预算与可用现金|无此告警|CRITICAL CASH_GAP|

各条独立判断。归因收入超过总收入属于无效输入。自然光环比仅描述收入构成，不能证明广告带来的增量。
假设每次转化售出一件，毛利率由调用方提供。标准占资以 30 天月度 GMV 匀速折算，
未按存货成本拆分。补货按立即下单、途中无其他到货、单次付款模拟，账期影响 CCC，
付款日现金由调用方估算，跨 SKU 不共享现金。缺货提示不预测实际排名。

## 资源索引

- `engine.py` 提供离线计算与报告。
- `test_engine.py` 覆盖输入、计算边界、文档示例及 CLI。
- `SKILL.md` 提供字段定义与使用示例。
