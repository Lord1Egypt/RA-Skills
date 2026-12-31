# MCP v2.0.0 客户端迁移 / Client migration (2026-12-30)

AlphaLoom service change: 42 → 34 tools, 12 old names removed, 4 new names added: `limit_pool`, `limit_up_seal`, `list_tools_catalog`, `describe_tool`. The original contract migration was released as Skill v2.0.0; the MCP server's self-reported version is currently still 0.1.0. Do not infer the working contract from that version alone.

The [schema snapshot](mcp-contract-v2.json) was obtained from the public manifest and anonymous JSON-RPC tools/list on December 30; `all=34`, `intraday=10`, `review=13`, `lite=6` were cross-checked. The official default remains `https://alphaloom.yhspark.cn/api/mcp`. A custom endpoint must be explicitly selected, verified over HTTPS, and never selected as a silent fallback. Live tools/list and actual dated readiness always take precedence over the snapshot.

| 旧工具 / Removed name | 新调用 / Replacement | 注意 / Response boundary |
|---|---|---|
| `limit_stats` | `market_overview({"section":"limit_stats"})` | 直接统计对象；不假定有完整 tradingDate/readiness。 |
| `limit_up_promotion_stats` | `market_overview({"section":"promotion"})` | tradingDate、sealRate、boardDistribution、promotionStats。 |
| `multi_day_ladder` | `limit_up_ladder({"days":5})` | 1=单日结构，2–15 返回 days 数组。 |
| `limit_up_pool` | `limit_pool({"type":"zt"})` | 明细 items[]，minBoards/maxBoards 只对 zt 生效。 |
| `broken_limit_pool` | `limit_pool({"type":"zb"})` | 炸板明细，不使用默认 zt。 |
| `limit_down_pool` | `limit_pool({"type":"dt"})` | 跌停明细，不使用默认 zt。 |
| `stock_kline` | `stock_quote({"code":"600519","klineLimit":60})` | 5–240；报价字段平铺 + klines[]，不再假定 quote 包装。 |
| `seal_heatmap` | `limit_up_seal({"view":"heatmap"})` | 封单额、封流比与 items[]。 |
| `seal_timeline` | `limit_up_seal({"view":"timeline"})` | buckets[]、lanes[]；不同于热力图结构。 |
| `sector_constituents` | `sector_capital_flow({"sectorCode":"BK0447"})` | 使用已核实板块代码；date 只对板块总榜有效，下钻非历史日回放；上限80条。 |
| `dragon_tiger_feedback` | `dragon_tiger_list({"view":"feedback","date":"2026-12-25"})` | date 是验证日 T，T-1 上榜与 T 日反馈；summary/stocks/actors。 |
| `hot_money_seat_map` | `dragon_tiger_list({"view":"seat_map"})` | 席位图谱；view=board 才使用 rangeDays=1/3。 |

When a task requires date/readiness confirmation, call `market_overview(section=all)` only if the role is authorized for that mode; otherwise use an authorized dated source or report the verification gap. Never substitute the latest day for a requested non-trading day. Preserve the previous mode grants; a merged name does not grant every mode. See the exact 12-role policy in [preset-permissions-v2.json](preset-permissions-v2.json). For `days`, single=1 and multiple=2–15; for `klineLimit` and `sectorCode`, absent/present means omission or a validated value respectively. The direct CLI supports `--preset <slug>` to filter lists and validate the exact role modes. The host must pin this setting and enforce modes at execution time, not merely mention them in prompts.

Discovery helpers: `list_tools_catalog({"keyword":"封单"})`, `describe_tool({"tool_name":"limit_up_seal"})`. Discovery is not permission; the lite list need not include all tools that remain callable. In particular review profile exposes `daily_replay_upsert` and `next_day_plan_upsert`.

Public-roundtable presets have no account-private reads and no side effects. Never attach a private workflow or unfiltered generic client to a public group. Private workflows must obtain explicit user authorization before `watchlist_list` or `next_day_plan_list`; tool `auction_expectation_diff` involves private plan data and writes verification snapshots from 09:25 and post-close, so both permissions are required. The six currently non-read-only annotated tools are `watchlist_upsert`, `daily_replay_upsert`, `ai_market_brief`, `next_day_plan_upsert`, `auction_expectation_diff`, `alert_rule_upsert`. The direct CLI requires explicit `--allow-private` and/or `--allow-write` for these applicable actions. These flags do not replace user approval or host-side authorization.

Upgrade checklist / 升级检查：更换所有调用名和模式参数，按响应结构解析，核验日期与状态；重新导入通用/DSH 预设、受控 MCP 桥接与 Skill；单独审核自动任务关联的私人读写；先跑契约测试，然后再重建、审核发行包。No automatic remote publication or order execution is part of this migration.
