---
name: alphaloom-sector-rotation
description: Analyze A-share theme cycles, sector capital flows, high/low rotation quadrants, and constituent resonance using AlphaLoom objective MCP tools.
---

# 主线题材轮动与资金共振观察

> **合规红线**：仅用于客观统计与历史复盘，不荐股、不构成投资建议。严禁引入或调用交割单工具（`trade_journal_summary`、`trade_journal_add`）。

## 接入方式

- **MCP 客户端**：直接使用已挂载的 AlphaLoom 远程 Streamable HTTP 工具（配置见 `../../configs/mcp.json`）。
- **无 MCP 客户端（零依赖直连）**：使用 `python3 ../../scripts/alphaloom_client.py list --with-schema` 核对实时参数 Schema 后调用：
  ```bash
  python3 ../../scripts/alphaloom_client.py call <tool_name> '<json_args>'
  ```

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义；可以用发现工具查契约，但不得借 Profile 扩大当前白名单或绕过私人数据、写入授权。2026-12-30 新契约见 `../../configs/mcp-contract-v2.json`。

## Guest 轻量模式（服务上线后）

游客只调用 `market_overview`、`theme_cycle_matrix`（days≤5、topThemes≤5）、`sector_capital_flow`（category=industry 或 concept、limit=10，禁止 sectorCode/sectorName 和 active_theme）。题材矩阵的 active_theme 归类缺标签时可能回退行业，区别于动态题材资金；板块资金保留 archiveNote（日期归档不保证最后一次收盘刷新）。不调用四象限矩阵、成分股下钻、封单时间轴、连续收阳或资讯，不输出对应结论。

无 Key 时先核对 Manifest `guest.enabled` 和实时工具清单，并遵守已固定角色的工具/模式白名单；仅真实已归档数据，近5个已收盘交易日。不可用明确说明，请勿以其他日期替代或模拟。下面是注册账户的完整模式。

## 适用场景

- 识别当日与近 N 日主线/次主线题材、轮动节奏与高低切象限。
- 对比行业/概念板块主力资金净流向与涨停时间轴共振情况。

## 推荐调用顺序

1. **定位市场主基调**：调用 `market_overview`、`theme_cycle_matrix`。
2. **扫描四象限与资金流**：调用 `sector_rotation_matrix`（低位启动 / 高位延续 / 高位分歧 / 低位休眠）与 `sector_capital_flow`。
3. **时间轴与封单共振验证**：分别调用 `limit_up_seal`（view=timeline，各题材首封与助攻梯队；view=heatmap，封单热力排序）。
4. **下钻成分股与趋势线**：按需调用 `sector_capital_flow`（传榜单中已核实的 BKxxxx 格式 sectorCode）与 `trend_streak_ladder`。
5. **补充客观催化线索**：调用 `financial_telegraph` 对齐当日资讯电报（仅作事件映射，不做主观外推）。

## 输出结构

1. **主线题材跨日矩阵摘要**
2. **板块高低切四象限分布表**（水位分位、动量、冷却天数、涨停数）
3. **资金流向与首封时间轴共振记录**
4. **核心板块成分股强弱分层**（仅客观涨跌与资金排序）
5. **合规声明**

## 核对过的客观工具白名单（7 个）

- `market_overview`
- `sector_capital_flow`
- `sector_rotation_matrix`
- `theme_cycle_matrix`
- `limit_up_seal`
- `trend_streak_ladder`
- `financial_telegraph`

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
