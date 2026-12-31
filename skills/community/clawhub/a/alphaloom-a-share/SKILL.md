---
name: alphaloom-a-share
description: Umbrella entry point for AlphaLoom (织盘) objective A-share short-term market reviews, linking 5 modular atomic skills under skills/ and 12 trading presets under presets/.
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# AlphaLoom Skill（织盘 · 客观复盘总入口）

Use this Skill package for **objective, data-grounded A-share short-term reviews** powered by AlphaLoom's remote Streamable HTTP MCP endpoint (`https://alphaloom.yhspark.cn/api/mcp`).

> **Scope & Compliance Red Line**: Objective statistics and historical review ONLY. Do NOT provide stock recommendations or investment advice. Do NOT invoke `trade_journal_summary` or `trade_journal_add`.

## v2.0.0 Migration and Tool Scope

The 2026-12-30 service contract has 34 tools. Use `./configs/mcp-migration-v2.md`, `./configs/mcp-contract-v2.json` and `./configs/preset-permissions-v2.json` for names, modes, schemas and least-privilege rules. Profiles only filter discovery; they are not access controls. Public role presets forbid private account reads and side effects; never widen grants by loading another Skill. Personal workflows require separate authorization for private reads and explicit approval for writes.

## Guest 无 Key 模式（服务上线后可用）

Guest 不用注册、不用 Key；需先读取同一 MCP 端点的 Manifest，确认 `guest.enabled=true`，然后用 `tools/list` 核对实际工具和 Schema。若服务尚未开放，访问 https://alphaloom.yhspark.cn/register 注册后申请 Key；不能用其他来源的公用 Key 替代。未配置 Key 时直连客户端自动进入 Guest，已有 Key 时保持原有模式，鉴权失败不会降级。

- Guest 限最近5个已收盘交易日及真实已归档数据；没有快照就提示不可用，不用实时或模拟数据替代。日K最多20根是5日窗口的明确例外，报价为前复权归档收盘价；竞价快照阶段、板块归档说明必须保留。每日20次/IP、6次/分钟，另有全局每日限额；交易日09:15–10:30暂停。
- 匿名工具：`market_overview`、`sentiment_radar`、`limit_up_ladder`（最多5日）、`limit_pool`、`stock_search`、`stock_quote`（收盘数据、最多20根日K）、`sector_capital_flow`（仅行业/概念前10、不下钻）、`dragon_tiger_list`（board、rangeDays=1）、`auction_monitor`（历史快照）、`limit_up_calendar`（近5日）、`theme_cycle_matrix`（最多5日/5题材）、`list_tools_catalog`、`describe_tool`。
- 游客执行仅限实时清单、本地 Guest 白名单和已固定角色/模式权限三者交集。缺少必要证据时明确标注受限或提示注册；不跨角色扩权，不读写个人账户，不调用 AI 生成或高级研究。

四个 Skill 支持轻量游客模式：大势温度计、板块轮动、龙虎榜、竞价复盘。纪律风控仅注册账户。所有12个交易角色仍可免费安装，但游客只能使用其角色权限和 Guest 白名单/模式交集，不足处需说明。完整功能保留现有 Free/Pro/Max 权益。

无 Key 手工配置：`./configs/mcp-guest.json`。运行 CLI 可省略 API Key 环境变量；先确认 Manifest。以下为注册账户完整模式。

## OpenClaw / Local Runtime

In OpenClaw or another MCP-capable local environment, prefer the `alphaloom` MCP tools exposed by `https://alphaloom.yhspark.cn/api/mcp`. When no MCP client is available, use the bundled zero-dependency client as the fallback:

```bash
# Optional: export ALPHALOOM_API_KEY="al_xxx" (registered mode).
python3 ./scripts/alphaloom_client.py manifest
python3 ./scripts/alphaloom_client.py list --with-schema
python3 ./scripts/alphaloom_client.py call market_overview '{}'
```

## Connection Options

1. **MCP Client**: Configure `./configs/mcp.json` with your `al_xxx` Bearer API Key.
2. **Zero-Dependency Direct Python Client**:
   ```bash
   export ALPHALOOM_API_KEY="al_xxx"
   python3 ./scripts/alphaloom_client.py manifest
   python3 ./scripts/alphaloom_client.py list --with-schema
   python3 ./scripts/alphaloom_client.py call market_overview '{}'
   ```

## Modular Atomic Skills (`./skills/`)

- **`./skills/auction-review/SKILL.md`**: 昨日计划 vs 今日竞价对照验证 + 连板梯队
- **`./skills/sector-rotation/SKILL.md`**: 主线题材轮动与资金共振观察
- **`./skills/dragon-tiger/SKILL.md`**: 龙虎榜与席位结构客观统计
- **`./skills/market-regime/SKILL.md`**: 大势温度计与市场广度评估
- **`./skills/discipline-guard/SKILL.md`**: 盘前盘后计划与情绪风控自检

## Presets Matrix (`./presets/` & `./presets/dsh/`)

Load one of the 12 presets (6 general roles + 6 famous traders, 1:1 mirrored in `./presets/` and `./presets/dsh/`) depending on the review lens needed. See `./presets/README.md` for 10-second mount guides.

> **Parameter Safety**: Never guess unverified `inputSchema` arguments—inspect live schemas via `tools/list` before passing non-empty arguments.

---

> 免责声明：以上内容仅基于公开数据的客观统计与历史复盘整理，不构成任何证券投资建议、个股推荐或买卖依据。股市有风险，决策需独立审慎。
