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

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义；可以用发现工具查契约，但不得借 Profile 扩大当前白名单或绕过私人数据、写入授权。2026-12-30 新契约见 `../../configs/mcp-contract-v2.json`。

## Guest 轻量模式（服务上线后）

纪律风控仅注册账户并配置有效 Key 后运行。Guest 不运行本工作流，不调用个人计划、自选股或预警、复盘写入；请用户注册 https://alphaloom.yhspark.cn/register。

无 Key 时先核对 Manifest `guest.enabled` 和实时工具清单，并遵守已固定角色的工具/模式白名单；仅真实已归档数据，近5个已收盘交易日。不可用明确说明，请勿以其他日期替代或模拟。下面是注册账户的完整模式。

## 适用场景

- 盘前核对观察清单与计划触发/放弃条件是否完整、客观、可量化。
- 盘后排查监管异动偏离值红线、炸板/跌停负反馈扩散，并辅助沉淀次日观察计划。

> 本 Skill **不涉及**交割单记录或盈亏归因，仅用于客观盘面风控与计划纪律自检。

## 推荐调用顺序

1. **市场风险背景扫描**：调用 `market_overview`（默认 section=all，含日期/状态及涨跌停统计）、`sentiment_radar`、`limit_pool`（分别 type=zb、dt）。
2. **清单与计划一致性检查（仅用户明确授权的私人会话）**：读取 `next_day_plan_list`、`watchlist_list`。公共圆桌跳过私人信息；如需调用 `auction_expectation_diff`，必须先明确批准写入（09:25 后及盘后幂等写回核验快照，并指定 targetDate）。
3. **监管异动测算**：对高标与自选重点标的调用 `stock_anomaly_check`（3日/10日/30日累计偏离值与触发线）。
4. **写入操作需用户明确确认**：仅在用户明确审核并同意后，方可调用 `next_day_plan_upsert`、`daily_replay_upsert` 或 `alert_rule_upsert`。

## 输出结构

1. **极端情绪与负反馈风险核查清单**（跌停家数、炸板率、高位断板反馈）
2. **重点标的监管异动偏离值表**
3. **计划完备性自检结果**（是否明确预期区间、量能门槛与放弃条件）
4. **合规声明**

## 工具白名单（11 个，私人读取与写入需分别授权）

- `data_source_status`
- `market_overview`
- `limit_pool`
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
