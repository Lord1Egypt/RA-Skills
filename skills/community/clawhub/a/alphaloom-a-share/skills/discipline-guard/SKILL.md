---
name: alphaloom-discipline-guard
description: Run objective pre-open/post-close checklist audits covering regulatory anomaly deviations, loss-effect indicators, and plan adherence without trade logging.
---

# 盘前盘后计划与情绪风控自检

> **合规红线**：仅用于客观统计与历史复盘，不荐股、不构成投资建议。严禁引入或调用交割单工具（`trade_journal_summary`、`trade_journal_add`）。

## 接入方式

- **MCP 客户端**：直接使用已挂载的 AlphaLoom 远程 Streamable HTTP 工具（配置见 `../../configs/mcp.json`）。
- **无 MCP 客户端（零依赖直连）**：使用 `python3 ../../scripts/alphaloom_client.py list --with-schema` 核对实时参数 Schema 后调用：
  ```bash
  python3 ../../scripts/alphaloom_client.py call <tool_name> '<json_args>'
  ```

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义。

## 适用场景

- 盘前核对观察清单与计划触发/放弃条件是否完整、客观、可量化。
- 盘后排查监管异动偏离值红线、炸板/跌停负反馈扩散，并辅助沉淀次日观察计划。

> 本 Skill **不涉及**交割单记录或盈亏归因，仅用于客观盘面风控与计划纪律自检。

## 推荐调用顺序

1. **市场风险背景扫描**：调用 `market_overview`、`limit_stats`、`sentiment_radar`、`broken_limit_pool`、`limit_down_pool`。
2. **清单与计划一致性检查**：调用 `next_day_plan_list`、`watchlist_list`、`auction_expectation_diff`。
3. **监管异动测算**：对高标与自选重点标的调用 `stock_anomaly_check`（3日/10日/30日累计偏离值与触发线）。
4. **写入操作需用户明确确认**：仅在用户明确审核并同意后，方可调用 `next_day_plan_upsert`、`daily_replay_upsert` 或 `alert_rule_upsert`。

## 输出结构

1. **极端情绪与负反馈风险核查清单**（跌停家数、炸板率、高位断板反馈）
2. **重点标的监管异动偏离值表**
3. **计划完备性自检结果**（是否明确预期区间、量能门槛与放弃条件）
4. **合规声明**

## 核对过的客观工具白名单（13 个）

- `data_source_status`
- `market_overview`
- `limit_stats`
- `limit_down_pool`
- `broken_limit_pool`
- `sentiment_radar`
- `stock_anomaly_check`
- `next_day_plan_list`
- `auction_expectation_diff`
- `watchlist_list`
- `alert_rule_upsert`
- `next_day_plan_upsert`
- `daily_replay_upsert`

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
