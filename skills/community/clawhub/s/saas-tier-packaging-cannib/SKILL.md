---
name: saas-tier-packaging-cannib
display_name: "SaaS 套餐分级定价（Good-Better-Best）、功能打包与老客降级蚕食（Cannibalization）模拟器"
version: "1.0.0"
description: "Simulate cohort migration, annualized revenue changes and gross margins before a three-tier pricing launch."
description_zh: "上线前模拟三档套餐迁移、降级损失、功能门槛增收及高用量毛利风险。"
---
# SaaS 三档定价模拟

适用于改价、调整席位或用量上限、迁移功能及评估老客保价方案。仅为定价模拟辅助工具，不构成最终审计结论或实际业绩预测。
所有方案和阈值均为**拟议 / PENDING_POLICY_PARAM**。仅使用脱敏输入。

## 使用示例

Python 3.10+，仅标准库。在本目录运行，示例数据可另存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一，路径为 `-` 时读标准输入。支持 UTF-8（可带 BOM）。
`--format json|md` 默认 md。成功返回 0，包括仅 WARNING。启用 `--strict-exit` 时有 CRITICAL 返回 2。
输入或参数错误返回 1，错误写入标准错误流。演示含红线，第一条返回 2，第二条返回 0。

```json
{
  "seat_cost": "2",
  "usage_cost": "0.05",
  "margin_floor_pct": 60,
  "leakage_limit_pct": 10,
  "tiers": [
    {"name":"Good","price":50,"seats":5,"usage":100,"features":["export"]},
    {"name":"Better","price":120,"seats":10,"usage":250,"features":["export","sync"]},
    {"name":"Best","price":250,"seats":20,"usage":1000,"features":["export","sync","audit"]}
  ],
  "cohorts": [
    {"id":"Team_A","accounts":3,"current_tier":"Good","current_price":50,"seats":4,"usage":80,"requires":["sync"],"wtp":120}
  ]
}
```

示例三户均因 sync 迁入 Better，原 ARR 1800 元，新 ARR 4320 元，门槛增收 2520 元，无告警，返回 0。

## JSON 输入

除标明可选外均必填，禁止多余键及重复键。字段名和字符串值不得包含 C0、DEL 或 C1 控制字符。
数值可用 JSON 数或十进制定点字符串。字符串须完整匹配 `-?[0-9]{1,12}(?:\.[0-9]{1,6})?`，
JSON 数还须符合 JSON 语法。范围 0 至 999999999999，两种写法均拒绝指数、非有限数、布尔及负数。
小数位数按输入计，含末尾的零。通过字段校验后，负零归零。金额单位元，使用单户包月价。

|位置|字段|约束|
|---|---|---|
|根对象|seat_cost, usage_cost|每席每月基础设施成本、每单位 AI 用量成本，最多 6 位小数|
|根对象|margin_floor_pct, leakage_limit_pct|可选，百分数 0 至 100，最多 6 位小数，默认分别 60、10|
|根对象|tiers, cohorts|套餐对象数组和非空同质客群对象数组|
|套餐|name|依次为 Good、Better、Best，各一次|
|套餐|price|正月费，最多 2 位小数，逐档严格递增|
|套餐|seats, usage, features|席位上限、月用量上限、功能数组，逐档不得减少或移除功能|
|客群|id, accounts|唯一客群标识、正整数户数|
|客群|current_tier, current_price|原档位（三档名之一）、正原月费，最多 2 位小数|
|客群|seats, usage, requires|单户实际席位数、月用量、必需功能数组|
|客群|wtp, grandfather|最高可接受月费，非负，最多 2 位小数。保价标记可选，布尔，默认 false|

`wtp` 在保价时也必须有效。接受 `0`、`-0.0`、`"0.00"`，拒绝 `0.000`、`"0.000000"`、`1.000`。
套餐和客群的 seats 为正整数，usage 为非负整数。仅 usage 为零时可带 1 至 6 位全零小数，
如 `0.0`、`"0.0"`、`"-0.0"`、`-0.000000`。非零 usage 必须无小数点，拒绝 `1.0` 和 `"1.0"`。
功能数组可空，元素不得重复。标识和功能名按大小写精确匹配，
须符合 `[A-Za-z][A-Za-z0-9_-]{0,47}`，排除不区分大小写的 NaN、Inf、Infinity。

## 判定与边界

|顺序或指标|规则|
|---|---|
|保价|grandfather 为 true 时保留原价及权益，跳过新档与支付意愿筛选，仍检查单户毛利|
|需求|选择两项上限均 ≥ 需求且包含全部必需功能的最低价档。无匹配则 NO_FIT_CHURN，WARNING NO_FIT|
|支付|最低可用价 > wtp 则 PRICE_SHOCK_CHURN，WARNING PRICE_SHOCK。相等可迁入|
|迁入|月费相对原价增加、相等、降低分别为 UPGRADE、UNCHANGED、DOWNGRADE，按收入变化划分|
|增收归因|原档对应的新方案无法满足需求时，正差额全归门槛增收，否则全归提价|
|降级损失率|降级损失 / 原 ARR × 100 > leakage_limit_pct 触发 DOWNGRADE_LEAKAGE，等于不触发|
|净变化|新 ARR − 原 ARR < 0 触发 NEGATIVE_ARR，等于不触发|
|毛利率|（月收入 − 月成本）/ 月收入 × 100 < margin_floor_pct 触发，等于达标|

后三项均为 CRITICAL。月成本 = 席位 × seat_cost + 用量 × usage_cost。
三档均按双上限检查 CAP_MARGIN，有迁入时再按总收入及总成本检查 TIER_MARGIN。
单户不达标时，若仅席位成本已超标报 ACCOUNT_MARGIN，否则报 POWER_USER。比较使用未舍入值。

## JSON 输出

数值均为定点字符串，零统一为 "0"。ROUND_HALF_UP 舍入，金额 2 位，成本及百分数 6 位，户数为整数。

- 根对象含 title、policy、disclaimer（标题、拟议标记、免责声明），margin_floor_pct、leakage_limit_pct、net_change_floor（固定 0 元）和以下四项。
- waterfall 对象内 before_arr、after_arr 为迁移前后月收入乘 12。
  net_change = price_lift + gate_upsell − downgrade_loss − elasticity_churn − no_fit_churn，
  分别为提价、门槛增收、降级损失、价格流失、无匹配流失，分项均为非负年额。
  leakage_pct 为降级损失率。accounts_before、accounts_after 为前后户数，
  arpu_before、arpu_after 为各期月收入除以当期户数（含保价），全流失后为 null。
- migrations 数组逐客群含 id、accounts、current_tier、status（见上表，保价为 GRANDFATHERED）、
  target（新档名、保价 Legacy 或流失 null）、gates（成功迁入时原档新方案未满足的 seats、usage、features 名称数组，其余为空）、
  old_price、new_price、monthly_cost、margin_pct、arr_delta（单户原月费、新月费、新月成本、毛利率及整群年额变化）。
  流失后月费及成本为零，毛利率为 null。
- tier_checks 数组含 name、accounts（迁入户数）、cap_cost、cap_margin_pct（满额单户成本与毛利率）、
  actual_margin_pct（迁入毛利率，无迁入为 null）。保价户不计入新档。
- alerts 数组含 level（WARNING 或 CRITICAL）、code（见上文）、scope（cohort、tier 或 portfolio）、
  target（客群 id、档名或 ARR）、message（中文说明）。无告警为空数组。

静态情景假设同群行为一致、全年月费与用量不变。未估计随机流失概率、税费、账期折算或新增获客。

## 资源索引

- `engine.py` 提供离线 CLI 和内置演示。
- `test_engine.py` 提供 unittest 边界、对账与命令行测试。
