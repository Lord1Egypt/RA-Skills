---
name: hotel-revpar-overbook-calc
display_name: "酒店/航司/场馆收益管理（RevPAR / ADR / 入住率）、超售防溢出与动态底价核算器"
version: "1.0.0"
description: "Reconcile revenue KPIs and commissions, optimize extra bookings and check channel prices."
description_zh: "按单期容量复核收益、佣金与转送风险，给出受 SLA 约束的超售量及保本报价。"
---
# 使用示例

适用于酒店单日、单航班或单场次的经营复盘与下一同容量时段的售量决策。Python 3.10+，仅标准库，在技能目录运行。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

--demo 与 --input 二选一，路径为 - 时读取标准输入。--format 可选 json（默认）或 md。
输入错误返回 1。有效输入默认返回 0，加 --strict-exit 时有 CRITICAL 返回 2，其余返回 0。
内置演示触发 OTA_UNDERCUT 和 WALK_SLA。以下 UTF-8 JSON 可保存为 case.json，或传给标准输入。

```json
{
  "sector": "hotel", "available_rooms": 2, "rooms_sold": 2, "recorded_walks": 0,
  "room_rev": 400, "other_rev": 60, "operating_cost": 200,
  "marginal_housekeeping_cost": 80, "direct_rate": 200,
  "channels": [
    {"id": "OTA_A", "revenue": 200, "commission_pct": 20, "commission": 40, "rate": 200}
  ],
  "reported": {"occupancy_pct": 100, "adr": 200, "revpar": 200,
               "net_revpar": 180, "trevpar": 230, "goppar": 110},
  "overbooking": {
    "no_show_pct": 30, "cancel_pct": 20, "walk_penalty": 150,
    "relocation_cost": 50, "max_walk_pct": 5, "max_extra": 2, "planned_extra": 1
  }
}
```

示例无预警。经济最优、SLA 上限和建议超售量均为 1，预计转送率 4.16666667%，渠道保本价 100.00 元。

## 输入约定

除 reported 外均必填，拒绝额外键、重复键、布尔数、非有限数、指数记法和空文档。
数量用 JSON 整数。金额（元）与百分数用普通十进制数或数字字符串，整数部分最多 16 位，小数最多两位。
金额默认 0 至 10^12，百分数为 0 至 100 的百分点。负零按零计。

|字段|定义与范围|
|---|---|
|sector|hotel、airline 或 venue，分别按房晚、座位、票位计|
|available_rooms / rooms_sold / recorded_walks|可用量 C 为 1–2000，已售量 S 为 1–3000（含转送），已记录转送为 0–S|
|room_rev / other_rev / operating_cost|佣金前主营收入 R、附加收入、未含渠道佣金的经营成本|
|marginal_housekeeping_cost / direct_rate|单份边际服务成本 H、同条件直销报价|
|channels|0–100 条 OTA 记录，剩余主营收入视为直销|
|channels[].id / revenue / commission_pct / commission / rate|唯一匿名代号（大写字母起始，其后最多 23 个大写字母、数字或下划线）、主营收入、佣金率（≤99.99）、账列佣金、同条件报价|
|reported|可选非空对象，键为下表任意 KPI，报送值上限 10^15，net_revpar、goppar 可为负且绝对值同限|
|overbooking.no_show_pct / cancel_pct|历史未到与取消均以全部预订为分母，互斥且合计 ≤100|
|overbooking.walk_penalty / relocation_cost|每份拒载或转送赔偿、另行安置成本|
|overbooking.max_walk_pct / max_extra / planned_extra|拟议转送率上限、搜索上限 0–1000、计划超售量 0 至搜索上限|

## 计算和边界

各渠道佣金按收入乘佣金率逐条四舍五入到分，合计 F。T 为 R 加附加收入。
六项 KPI 均从原值独立计算，ROUND_HALF_UP 至两位，任一报送值不等即 CRITICAL（KPI_MISMATCH）。

|kpis 键|公式|
|---|---|
|occupancy_pct|100 × S / C|
|adr|R / S|
|revpar|R / C|
|net_revpar|(R − F) / C|
|trevpar|T / C|
|goppar|(T − F − operating_cost) / C|

令 q 为到场概率（1 减总缺席比例），超售 b 时到场数 X 服从二项分布 Bin(C+b,q)。
空置成本 U = ADR − H，转送成本 V = 赔偿 + 安置。最小化 U × 期望空置量 + V × 期望转送量。
从零开始，仅当 q > 0 且 U × P(X < C) > V × P(X ≥ C) 时多接一单，平局取小。
U 非正时取零。精确递推二项概率，不用舍入后的 ADR 或转送率决策。
转送量为 max(X − C, 0)，期望值除以总预订 C+b 得转送率，随 b 非递减。建议量取经济最优与 SLA 允许最大量的较小者。

|触发条件（等于边界不触发）|等级与代码|
|---|---|
|S − recorded_walks > C|CRITICAL UNRECORDED_WALKS|
|账列佣金与重算不等 / 渠道收入合计 > R|CRITICAL COMMISSION / CHANNEL_REVENUE|
|计划预计转送率 > 拟议上限|CRITICAL WALK_SLA|
|计划超售 > 经济最优|WARNING ABOVE_OPTIMUM|
|直销报价 < H / 渠道报价 < H ÷ (1 − 佣金比例) 的向上取分值|WARNING DIRECT_FLOOR / OTA_FLOOR|
|渠道报价 < 直销报价|WARNING OTA_UNDERCUT|

## JSON 输出

- title、sector、policy、disclaimer 为标题、场景、政策标记、免责声明，kpis 为上述六项。
- commission_total、direct_floor、direct_rate 为 F、H、直销报价。channels 每项为 id、expected_commission、commission、floor、rate（代号、重算佣金、账列佣金、保本价、报价）。
- overbooking 包含 absence_pct、spoilage_cost、walk_cost（缺席百分点、U、V），整数 max_extra、planned_extra、optimal_extra、sla_extra、recommended_extra（搜索、计划、最优、SLA、建议超售量），以及 expected_walks、walk_pct、max_walk_pct（计划预计转送量、预计转送百分点、上限）。
- 除整数数量外，数值为定点字符串，expected_walks 和 walk_pct 保留八位，其余两位。alerts 为含 level、code、message 的数组，无预警为 []。Markdown 展示对应复核结果。

所有策略边界均为拟议 / PENDING_POLICY_PARAM。本工具仅辅助测算，不构成最终审计结论或销售授权。
假定各单独立同分布、报价可比且需求充足，不覆盖团体相关性、分舱联动、场地空间承载或固定成本回收。冲突时仍按输入重算，须先核实数据。

## 资源索引

- engine.py 提供 CLI、内置演示和计算函数。
- test_engine.py 提供边界、枚举和命令行测试。
