---
name: museon-ugc-ops
version: 1.0.0
description: MuseOn 社媒增长技能包（适配智谱 AutoClaw 澳龙与 OpenClaw）。支持品牌档案、TikTok/Instagram/YouTube/小红书社媒与广告调研、爆款视频拆解、Hook 库、拍摄 Brief、Campaign 诊断、一方账号体检与合规 API 发布。
metadata:
  openclaw:
    homepage: https://www.museon.ai
    emoji: "📈"
    requires:
      bins: []
      env: []
---

# MuseOn Social Growth（AutoClaw / OpenClaw Skill）

本技能包驱动 **MuseOn Social Growth**（30 个 `ugc_*` MCP 工具 + 8 套专家 SOP），帮助品牌与增长团队在 AutoClaw / OpenClaw 中端到端完成海外（TikTok / Instagram / YouTube）与国内（小红书）社媒增长运营。

## 连接方式（二选一）

1. **首选：远程 Streamable HTTP MCP（OAuth 2.0 DCR）**
   - 按同目录 `openclaw.json` 将 `https://mcp.museon.ai/mcp?toolset=ugc-ops` 注册到 `~/.openclaw/openclaw.json`（若客户端未内置远程 OAuth 弹窗，可用 `npx -y mcp-remote https://mcp.museon.ai/mcp?toolset=ugc-ops --header "X-Museon-Toolset: ugc-ops" --header "X-Museon-Client: openclaw"` 走本地 loopback OAuth 浏览器授权）。
2. **CLI 备选（`@museon/cli`）**
   - 如运行在本地终端环境，也可通过 `museon` CLI + `museon skills install` 直接调用同等 UGC Ops v2 接口。

## 8 大专家工作流（同步提供于 MCP `prompts/list`）

- `competitor-radar` — 品牌竞品社媒雷达
- `voc-painpoint-miner` — 评论区用户痛点挖掘
- `viral-format-scout` — 爆款内容形态扫描
- `creator-overlap-finder` — 竞品重合达人反查
- `video-teardown-to-blueprint` — 爆款视频拆解转拍摄蓝图
- `hook-remix-for-brand` — 高转化 Hook 套壳改写
- `campaign-health-digest` — Campaign 健康诊断与爆款复盘
- `account-health-audit` — 账号健康诊断与增长处方

## 核心操作红线

1. **额度护栏**：先调 `ugc_credits_summary` 确认余额；付费调研/拆解/体检工具批量执行前先传 `dry_run: true` 向用户汇报预估消耗，并设置 `max_credits`（单次默认上限 25）。
2. **写操作两步确认**：首次调用写操作工具（如 `ugc_brand_upsert`、`ugc_brief_create`、`ugc_publish`）不得传 `confirmation_token`，将预览原文展示给用户并获得同意后再附带 `confirmation_token` 执行。
3. **证据真实性**：不编造数据、原帖链接或 ID；仅使用 API 合规发布，不包含 AI 图文/视频生成工具。
4. **凭据安全**：严禁向用户索要密码、验证码或 Token；遇 `401` 引导重新完成 OAuth 授权。
