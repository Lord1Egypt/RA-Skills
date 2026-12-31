---
name: alphaloom-market-regime
description: Assess A-share market breadth, six-dimension sentiment radar, limit-up calendar history, and multi-day progression cycles objectively.
---

# 大势温度计与市场广度评估

> **合规红线**：仅用于客观统计与历史复盘，不荐股、不构成投资建议。严禁引入或调用交割单工具（`trade_journal_summary`、`trade_journal_add`）。

## 接入方式

- **MCP 客户端**：直接使用已挂载的 AlphaLoom 远程 Streamable HTTP 工具（配置见 `../../configs/mcp.json`）。
- **无 MCP 客户端（零依赖直连）**：使用 `python3 ../../scripts/alphaloom_client.py list --with-schema` 核对实时参数 Schema 后调用：
  ```bash
  python3 ../../scripts/alphaloom_client.py call <tool_name> '<json_args>'
  ```

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义；可以用发现工具查契约，但不得借 Profile 扩大当前白名单或绕过私人数据、写入授权。2026-12-30 新契约见 `../../configs/mcp-contract-v2.json`。

## Guest 轻量模式（服务上线后）

游客只调用 `market_overview`、`sentiment_radar`、`limit_up_calendar`、`theme_cycle_matrix`（days=5、topThemes=5）、`limit_up_ladder`（days≤5）。使用 market_overview 确认历史交易日与就绪状态；不调用 data_source_status 或 stock_hot_rank，不输出未核实热度/状态。日历仅对应月份与近5个已收盘交易日交集；题材矩阵最早交易日的晋级率可能为 null，明确标注缺失而非0；保留 scoreBasis 与 archiveNote，不混淆情绪雷达、日历和题材评分。

无 Key 时先核对 Manifest `guest.enabled` 和实时工具清单，并遵守已固定角色的工具/模式白名单；仅真实已归档数据，近5个已收盘交易日。不可用明确说明，请勿以其他日期替代或模拟。下面是注册账户的完整模式。

## 适用场景

- 判断当前市场所处情绪周期阶段（冰点 / 修复 / 发酵 / 高潮 / 分歧 / 退潮）及广度变化。
- 对比月度涨停情绪日历与近期量能、连板高度、晋级率历史位置。

## 推荐调用顺序

1. **基础行情与状态**：调用 `data_source_status`、`market_overview`（明确 section=all 或省略，核对日期和 readiness）。
2. **六维情绪与晋级率**：调用 `sentiment_radar`，晋级率优先复用 `market_overview` 全景的 limitStats；仅需晋级数据时 section=promotion。
3. **周期定位与历史对比**：调用 `limit_up_calendar`、`theme_cycle_matrix`、`limit_up_ladder`（2–15 日，days 参数）。
4. **市场热度补充**：调用 `stock_hot_rank`；由已核实数据自行生成摘要，不调用有副作用的 AI 报告生成工具。

## 输出结构

1. **六大指数、成交额与涨跌广度快照**
2. **六维情绪雷达与晋级率指标表**
3. **近 N 日周期位置对照（含历史日历锚点）**
4. **风险偏好与亏钱效应客观描述**
5. **合规声明**

## 核对过的客观工具白名单（7 个）

- `data_source_status`
- `market_overview`
- `sentiment_radar`
- `limit_up_calendar`
- `theme_cycle_matrix`
- `limit_up_ladder`
- `stock_hot_rank`

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
