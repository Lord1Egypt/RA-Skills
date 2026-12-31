---
name: alphaloom-auction-review
description: Verify prior post-market plans against 09:25 call auction prints and review consecutive-board ladders using AlphaLoom objective MCP tools.
---

# 昨日计划 vs 今日竞价对照验证 + 连板梯队

> **合规红线**：仅用于客观统计与历史复盘，不荐股、不构成投资建议。严禁引入或调用交割单工具（`trade_journal_summary`、`trade_journal_add`）。

## 接入方式

- **MCP 客户端**：直接使用已挂载的 AlphaLoom 远程 Streamable HTTP 工具（配置见 `../../configs/mcp.json`）。
- **无 MCP 客户端（零依赖直连）**：使用 `python3 ../../scripts/alphaloom_client.py list --with-schema` 核对实时参数 Schema 后调用：
  ```bash
  python3 ../../scripts/alphaloom_client.py call <tool_name> '<json_args>'
  ```

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义；可以用发现工具查契约，但不得借 Profile 扩大当前白名单或绕过私人数据、写入授权。2026-12-30 新契约见 `../../configs/mcp-contract-v2.json`。

## Guest 轻量模式（服务上线后）

游客只调用 `market_overview`、`auction_monitor`（已收盘真实历史快照）、`limit_up_ladder`（days≤5）、`limit_pool`、`sector_capital_flow`（category=industry 或 concept、limit=10，禁止 active_theme 和下钻）。不读个人计划、不做预期差核验写入、不调用私人工具；缺少快照明确标记。保留 updatedAt、snapshotPhase、rankStatus、archiveNote；归档竞价/盘中快照不是最终收盘价，降级或缺失榜单不得补造。仅输出市场竞价温度与梯队、晋级/淘汰盘后客观统计。

无 Key 时先核对 Manifest `guest.enabled` 和实时工具清单，并遵守已固定角色的工具/模式白名单；仅真实已归档数据，近5个已收盘交易日。不可用明确说明，请勿以其他日期替代或模拟。下面是注册账户的完整模式。

## 适用场景

- 盘前 / 竞价定盘后（`09:25–09:30`）核对前一日盘后计划与今日实际集合竞价的预期差。
- 盘后汇总涨跌停统计、连板梯队晋级率与淘汰股结构。

## 推荐调用顺序

1. **校验数据状态与交易日**：调用 `data_source_status`、`market_overview` 确认交易日及快照状态。
2. **读取昨日计划（仅经用户授权的私人会话）**：调用 `next_day_plan_list` 获取预设观察区间、门槛成交额/未匹配量及触发/放弃条件。公共圆桌跳过此步。
3. **执行预期差对照（仅私人会话且用户明确批准写入）**：`auction_expectation_diff` 在 09:25 后及盘后会幂等写回个人计划核验快照，指定 targetDate 后才能调用；公共圆桌只使用 `auction_monitor` 的市场数据，不读取或写入计划。
4. **补充全市场竞价温度**：调用 `auction_monitor`、`sector_capital_flow` 核验昨日涨停开盘溢价与板块资金配合。
5. **复核连板梯队与亏钱效应**：通过 `market_overview`（默认 section=all，含 limitStats, promotionStats）、`limit_up_ladder`（days=1 单日、2–15 多日）与 `limit_pool`（type=zb 炸板、dt 跌停）核验；请求相同交易日。
6. **可选个股风控核验**：对计划内重点观察标的调用 `stock_anomaly_check`、`stock_limit_up_gene`。

## 输出结构

1. **数据口径与时间锚点**（交易日、快照来源说明）
2. **竞价温度总览表**（昨日涨停开盘溢价、高开抢筹、核按钮家数、弱转强统计）
3. **计划标的对照验证表**（参考 `../../examples/auction_review_template.md`）
4. **连板梯队与晋级/淘汰统计**（高标 → 首板，标注首次/最终封板时间与炸板次数）
5. **合规声明**

## 工具白名单（10 个，私人计划读取与快照写入需分别授权）

- `data_source_status`
- `market_overview`
- `next_day_plan_list`
- `auction_expectation_diff`
- `auction_monitor`
- `sector_capital_flow`
- `limit_up_ladder`
- `limit_pool`
- `stock_anomaly_check`
- `stock_limit_up_gene`

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
