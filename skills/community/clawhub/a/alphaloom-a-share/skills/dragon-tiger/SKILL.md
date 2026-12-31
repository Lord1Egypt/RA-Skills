---
name: alphaloom-dragon-tiger
description: Summarize A-share Dragon-Tiger list net flows, institutional vs. hot-money seat maps, historical seat profiles, and next-day feedback.
---

# 龙虎榜与席位结构客观统计

> **合规红线**：仅用于客观统计与历史复盘，不荐股、不构成投资建议。严禁引入或调用交割单工具（`trade_journal_summary`、`trade_journal_add`）。

## 接入方式

- **MCP 客户端**：直接使用已挂载的 AlphaLoom 远程 Streamable HTTP 工具（配置见 `../../configs/mcp.json`）。
- **无 MCP 客户端（零依赖直连）**：使用 `python3 ../../scripts/alphaloom_client.py list --with-schema` 核对实时参数 Schema 后调用：
  ```bash
  python3 ../../scripts/alphaloom_client.py call <tool_name> '<json_args>'
  ```

> **Schema 校验规则**：不要假设或编造未核实的 `inputSchema` 参数；首次传入非空参数前请先通过 `tools/list` 核对线上实时定义；可以用发现工具查契约，但不得借 Profile 扩大当前白名单或绕过私人数据、写入授权。2026-12-30 新契约见 `../../configs/mcp-contract-v2.json`。

## Guest 轻量模式（服务上线后）

游客只调用 `dragon_tiger_list`（view=board、rangeDays=1）、`limit_up_ladder`（days≤5）、`sector_capital_flow`（category=industry 或 concept、limit=10，禁止 active_theme 和下钻）。仅输出基础榜单与市场背景；不调用反馈、席位画像或异动测算。

无 Key 时先核对 Manifest `guest.enabled` 和实时工具清单，并遵守已固定角色的工具/模式白名单；仅真实已归档数据，近5个已收盘交易日。不可用明确说明，请勿以其他日期替代或模拟。下面是注册账户的完整模式。

## 适用场景

- 盘后梳理当日 1 日榜 / 3 日榜龙虎榜资金结构（机构 / 游资 / 量化 / 北向）。
- 追踪上一交易日上榜标的与买方席位的次日开盘溢价、晋级与负反馈（昨榜今验）。

## 推荐调用顺序

1. **拉取当日龙虎榜**：调用 `dragon_tiger_list`，view=board、rangeDays=1 或 3，查看净买额与关联概念。
2. **验证昨榜今验反馈**：调用 `dragon_tiger_list`，view=feedback、date=验证交易日 T，统计 T-1 榜单买方席位当日溢价与核按钮分布。
3. **绘制席位结构图谱**：调用 `dragon_tiger_list`，view=seat_map；如需单个席位历史画像（次日溢价、高开胜率、一日游率），调用 `get_hot_money_profile`。
4. **叠加板位与异动风险**：按需调用 `limit_up_ladder`、`stock_anomaly_check`、`sector_capital_flow`。

## 输出结构

1. **当日龙虎榜净买卖汇总表**（标的、上榜原因、机构净买、游资净买、概念）
2. **昨榜今验统计**（溢价均值、连板晋级数、回调/核按钮数）
3. **席位活跃度与历史画像特征**（客观统计，严禁将席位行为解读为确定性跟单信号）
4. **异动偏离值提示**
5. **合规声明**

## 核对过的客观工具白名单（5 个）

- `dragon_tiger_list`
- `get_hot_money_profile`
- `stock_anomaly_check`
- `limit_up_ladder`
- `sector_capital_flow`

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
