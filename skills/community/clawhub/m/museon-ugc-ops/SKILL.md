---
name: museon-ugc-ops
version: 1.0.1
description: MuseOn connects your AI assistant to social media research, content creation, creator marketing, publishing, and analytics tools. Use it to understand your market, discover what content works, and turn insights into your next campaign.
metadata:
  openclaw:
    homepage: https://www.museon.ai
    emoji: "📈"
    requires:
      bins: []
      env: []
---

# MuseOn Social Growth（MuseOn 社媒增长）

MuseOn connects your AI assistant to social media research, content creation, creator marketing, publishing, and analytics tools. Use it to understand your market, discover what content works, and turn insights into your next campaign.

With MuseOn, you can:

- **Market research** — Discover competitors, emerging content trends, and relevant creators across TikTok, Instagram, YouTube, and Xiaohongshu. Analyze audience comments to uncover customer needs, objections, and buying motivations.
- **Ad intelligence** — Research advertising creatives from Meta and TikTok, compare messaging and creative formats, and identify new angles for your campaigns.
- **Content creation** — Search a library of video hooks, break down reference videos into scenes and storytelling structures, and generate new hooks, scripts, and shot lists tailored to your brand.
- **Creator marketing** — Find creators in your niche and create shareable UGC production briefs with reference videos, timecoded scenes, talking points, visual directions, and creative guidelines.
- **Publishing and engagement** — Schedule or publish content on supported connected accounts, check publishing status, cancel upcoming posts, and configure automated direct messages on Instagram and Facebook.
- **Analytics and reporting** — Review account performance, track creator campaigns, identify standout posts, diagnose performance issues, and generate shareable reports.

Sign in with your MuseOn account to get started. Social media research does not require connecting your own social accounts. Publishing and account-specific operations require separate authorization. Actions are limited to your workspace permissions, and changes require your confirmation. Some research and analysis features consume MuseOn credits.

---

## 中文简介（MuseOn 社媒增长）

MuseOn 将社媒调研、内容创作、达人营销、账号运营和数据分析能力接入你的 AI 助手。通过自然语言对话，了解市场趋势、发现有效的内容形式，并将洞察转化为可执行的营销计划。

使用 MuseOn，你可以：

- **市场调研** — 覆盖 TikTok、Instagram、YouTube、小红书等社交平台，发现竞争品牌、热门内容趋势和相关创作者，分析用户评论，挖掘消费需求、购买动机与决策顾虑。
- **广告洞察** — 调研 Meta 和 TikTok 广告素材，对比竞品的营销卖点、创意形式和内容策略，寻找新的广告创意方向。
- **内容创作** — 搜索短视频开场素材库，拆解参考视频的镜头、节奏与叙事结构，结合品牌和产品特点生成创意开场、视频脚本及分镜清单。
- **达人营销** — 挖掘垂直领域创作者，生成可直接分享的 UGC 拍摄简报，包含参考视频、分镜时间轴、口播文案、画面指导和创作要求。
- **发布与互动** — 在已授权且支持发布的社媒账号上立即发布或定时发布内容，查看发布状态、取消待发布任务，并配置 Instagram 和 Facebook 自动私信。
- **数据分析与复盘** — 查看社媒账号表现，跟踪达人营销活动，识别表现突出的内容，诊断运营问题并生成可分享的数据报告。

登录 MuseOn 账号即可开始使用。社媒调研无需绑定个人社交账号，内容发布及账号相关操作需要单独授权。所有操作均受当前工作空间权限限制，涉及数据变更的操作需经用户确认。部分调研与分析功能会消耗 MuseOn 积分。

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

1. **额度护栏**：先调 `ugc_credits_summary` 确认余额；付费调研/拆解/体检工具批量执行前先传 `dry_run: true` 向用户汇报预估消耗，并设置 `max_credits`（单次默认上限 25）。追踪的创作者和帖子只在数据刷新过的那天扣额度，接入的账号每天扣（含自动私信，TikTok 免费），单价见 `ugc_credits_summary`。
2. **写操作两步确认**：首次调用写操作工具（如 `ugc_brand_upsert`、`ugc_brief_create`、`ugc_publish`）不得传 `confirmation_token`，将预览原文展示给用户并获得同意后再附带 `confirmation_token` 执行。
3. **证据真实性**：不编造数据、原帖链接或 ID；仅使用 API 合规发布，不包含 AI 图文/视频生成工具。
4. **凭据安全**：严禁向用户索要密码、验证码或 Token；遇 `401` 引导重新完成 OAuth 授权。
