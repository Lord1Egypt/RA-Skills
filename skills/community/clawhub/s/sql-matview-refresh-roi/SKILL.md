---
name: sql-matview-refresh-roi
display_name: "数仓物化视图（Materialized View）刷新成本 vs 实时查询扫描成本盈亏平衡测算器"
version: "1.0.0"
description: "Compare 30-day live and materialized costs, detect idle views and losses, and rank refresh plans under a freshness SLA."
description_zh: "核算物化视图与预聚合表的月度净节省，识别亏损与零命中，按业务时效筛选最低成本刷新方案。"
---
# 数仓物化视图刷新成本测算

适用于数仓预算评审、预聚合表保留复核和刷新调度选型。本工具仅为成本测算辅助工具，不构成最终审计结论。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 input.json 即可运行文件示例。

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

`--demo` 和 `--input <path>` 必选其一，路径为 `-` 时从标准输入读取。接受 UTF-8，可带 BOM。
`--format json|md` 默认 json。有效输入默认退出 0，指定 `--strict-exit` 后任一 CRITICAL 退出 2，只有警告仍退出 0。输入或参数错误写入标准错误并退出 1。`-h` 或 `--help` 显示帮助。

```json
{
  "views": [
    {
      "id": "daily_summary",
      "queries_per_day": 100,
      "avg_tb_scanned": "0.5",
      "price_per_tb": 5,
      "hits_30d": 3000,
      "refresh_runs_per_month": 720,
      "refresh_compute_cost": 2,
      "materialized_gb": 100,
      "storage_rate": "0.02",
      "slim_mv_query_scan_cost": 30,
      "full_cost_per_run": 2,
      "incremental_cost_per_run": "0.4",
      "sla_minutes": 60
    }
  ]
}
```

示例实时扫描 7500 美元，物化合计 1472 美元，净节省 6028 美元，ROI 为 418.03%。建议每 60 分钟增量刷新，月成本 320 美元，无预警，退出 0。演示另含亏损且零命中的视图，严格模式退出 2。

## 输入约束

顶层仅含 views 数组（1 至 1000 项）。每项须恰有以下字段，禁止重复键。
数字接受 JSON 数字或十进制字符串，非负，整数部分最多 24 位，小数最多 12 位。仅允许 ASCII 数字、可选前置负号和小数点，整数部分禁止多余前导零。负零归零，拒绝布尔值、指数、非有限值和空白。

|字段|含义|
|---|---|
|id|区分大小写的唯一标识，1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线、点或短横线|
|queries_per_day|实时基线每日查询次数，整数|
|avg_tb_scanned|实时单次平均扫描 TB|
|price_per_tb|每 TB 扫描美元单价|
|hits_30d|近 30 天实际下游命中次数，整数，独立于基线预测|
|refresh_runs_per_month|当前 30 天刷新次数，整数|
|refresh_compute_cost|当前每次刷新计算费，美元|
|materialized_gb|物化存储 GB|
|storage_rate|每 GB 每月美元存储费|
|slim_mv_query_scan_cost|物化后 30 天查询扫描总费，美元|
|full_cost_per_run、incremental_cost_per_run|候选全量、增量单次刷新美元费用|
|sla_minutes|正数，允许的最大刷新间隔，单位为分钟，拟议 / PENDING_POLICY_PARAM|

## 公式与边界

按 30 天计算，金额保留精确十进制值。ROI 百分数按 ROUND_HALF_UP 舍入到两位小数，风险判断使用舍入前的金额。

- live_cost = queries_per_day × avg_tb_scanned × price_per_tb × 30。
- refresh_cost = refresh_runs_per_month × refresh_compute_cost。storage_cost = materialized_gb × storage_rate。
- mv_total_cost = refresh_cost + storage_cost + slim_mv_query_scan_cost。net_savings = live_cost − mv_total_cost。
- roi_pct = 100 × net_savings ÷ (refresh_cost + storage_cost)，分母为零时返回 null。
- SLA 和候选间隔均为拟议 / PENDING_POLICY_PARAM。全量与增量各比较 5、15、60、1440 分钟。runs = 43200 ÷ 间隔。total_cost = runs × 对应单次费 + storage_cost + slim_mv_query_scan_cost。
- 可行方案按月总成本升序选择，同价优先更短间隔，再优先全量。仅在物化方案内择优。

|条件|结果|
|---|---|
|净节省 < 0|CRITICAL / NEGATIVE_ROI|
|净节省 = 0 或 > 0|保本或盈利，不触发亏损告警|
|hits_30d = 0|WARNING / ZERO_HITS，可与亏损并存|
|间隔 ≤ SLA 或 > SLA|分别纳入或排除|
|无可行候选|WARNING / NO_FEASIBLE_SCHEDULE，建议为 null|
|最低可行月成本 > live_cost|WARNING / LIVE_CHEAPER，相等不触发|

## 输出结构

JSON 顶层含 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）、views（按输入顺序）。数值均为无指数、无多余小数尾零的字符串，未定义值用 null。

- 每项含 id、hits_30d、sla_minutes、live_cost、refresh_cost、storage_cost、slim_mv_query_scan_cost、mv_total_cost、net_savings、roi_pct、candidates、recommendation、alerts。
- candidates 为八项数组，每项含 mode（full 或 incremental）、interval_minutes、runs、total_cost、eligible（布尔值）。recommendation 为选中的候选对象或 null。
- alerts 为数组，每项含 level、code（见边界表）、message（中文说明）。无告警时为空数组。Markdown 按视图列出费用、告警与候选表。

假设两种刷新方式均可用，单次费用固定，存储与物化扫描费不随间隔变化。间隔仅代理时效，未计刷新耗时、延迟或失败。零命中需结合业务周期复核。工具不连接数仓，不分析 SQL 执行计划或文件布局。

## 资源索引

- `engine.py` 提供离线 CLI 和脱敏演示。
- `test_engine.py` 提供标准库 unittest 测试。
