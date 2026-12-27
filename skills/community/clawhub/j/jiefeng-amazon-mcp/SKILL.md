---
name: jiefeng-amazon-mcp
description: All-in-one Amazon Seller Analytics, Reverse ASIN, Keyword Research, 24H PPC Dayparting & 2026 FBA Profit MCP Skill across 14 marketplaces (68 tools + 14 SOP workflows). Free to use upon login at jiefengxp.com/mcp (30,000 free monthly credits). | 借风析品 Amazon MCP：覆盖 14 大亚马逊站点的 68 个生产级选品、反查关键词、24H 广告分时与 2026 FBA 利润测算工具，登录即免费使用。
version: 1.0.1
author: JieFengXP
homepage: https://www.jiefengxp.com/mcp
tags:
  - amazon
  - ecommerce
  - mcp
  - keyword-research
  - fba
---

> **English (Current)** | **[简体中文版直达 ↓](#jiefeng-amazon-mcp-zh)** | **[Get Free API Key / 免费登录获取密钥](https://www.jiefengxp.com/mcp)**

<div align="center">

# JieFeng Amazon MCP Server (借风析品 Amazon MCP)

**Turn Claude, Cursor, Antigravity, Cherry Studio, or any AI client into a 24/7 Amazon Product Research, Keyword & PPC Analyst.**

[![MCP Protocol](https://img.shields.io/badge/MCP-Streamable%20HTTP-0f766e?style=flat-square)](https://www.jiefengxp.com/mcp)
[![Tools](https://img.shields.io/badge/Tools-68%20Production%20APIs-10b981?style=flat-square)](#-68-production-tools-across-6-categories)
[![Skills](https://img.shields.io/badge/SOP%20Skills-14%20Slash%20Workflows-2563eb?style=flat-square)](#-14-official-sop-agent-skills)
[![Marketplaces](https://img.shields.io/badge/Amazon%20Sites-14%20Marketplaces-f59e0b?style=flat-square)](#-key-highlights)
[![Free Tier](https://img.shields.io/badge/Free%20to%20Use-30%2C000%20Credits%2FMonth-16a34a?style=flat-square)](#-free-quota--zero-friction-access)

**English** | **[简体中文](https://github.com/hnnu09/jiefeng-amazon-mcp/blob/main/README.zh-CN.md)** | **[Get Free Endpoint](https://www.jiefengxp.com/mcp)** | **[Web Workbench](https://www.jiefengxp.com)** | **[Help Center](https://www.jiefengxp.com/help)**

<br />

<img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/mcp_overview.png" alt="JieFeng Amazon MCP Server Overview" width="820" />

</div>

---

## Why JieFeng Amazon MCP?

Amazon sellers and e-commerce analysts spend hours every week exporting CSVs across multiple tabs — category size, reverse ASIN keywords, ad campaigns, 2-hour rank checks, variation breakdowns, and FBA margin sheets — before making a single decision.

**JieFeng Amazon MCP** exposes **68 production Amazon market intelligence tools** and **14 official SOP Agent Skills** via a hosted **Streamable HTTP** MCP endpoint. Connect it in under 60 seconds and let your AI assistant run full multi-step teardowns directly in chat.

```mermaid
flowchart LR
    A["AI Client<br/>Claude / Cursor / Antigravity / Cherry Studio / Coze"] -->|"1 Prompt or /jf-* Skill"| B["JieFeng Amazon MCP<br/>Hosted Streamable HTTP"]
    B --> C["68 Market Data Tools<br/>14 Amazon Marketplaces"]
    C --> D["Category & Blue Ocean"]
    C --> E["Reverse ASIN & ABA"]
    C --> F["30-Day Strategy Timeline"]
    C --> G["24H PPC Dayparting"]
    C --> H["2026 FBA Profit Matrix"]
    D & E & F & G & H --> I["Structured Teardown Report<br/>& Actionable Bid/Margin Plan"]
```

---

## Key Highlights

- **14 Amazon Marketplaces**: `US`, `UK (GB)`, `DE`, `JP`, `CA`, `FR`, `IT`, `ES`, `MX`, `IN`, `BR`, `AU`, `AE`, and `SA` — all unlocked out of the box with localized currencies and calibrated search volumes.
- **68 Production Tools**: 66 specialized Amazon intelligence APIs + 2 free metadata/quota tools covering category research, reverse ASIN lookup, 2-hour rank tracking, full-variant PPC dissection, 30-day competitor strategy timelines, zombie ASIN discovery, and 2026 FBA profit calculation.
- **14 Official SOP Agent Skills**: Ready-to-use slash workflows (`/jf-asin-autopsy`, `/jf-blue-ocean-scout`, `/jf-ad-dayparting`, `/jf-keyword-matrix`, `/jf-profit-stress-test`, etc.) that chain multiple MCP tools like a senior Amazon operator.
- **Free to Use — No Credit Card Required**: Sign in at [jiefengxp.com/mcp](https://www.jiefengxp.com/mcp) to use the **Web Workbench, Chrome/Edge Extension, and Amazon MCP** for free. Every registered user receives **30,000 free credits/month** (`10,000/week` cap; normal calls cost `1–5` credits; `NO_DATA` and errors cost `0` credits; `40 req/min` rate limit).
- **Zero Local Infrastructure**: Hosted remote Streamable HTTP MCP — no headless browser, proxies, local database, or scraping scripts to maintain.

---

## Real-World Demo: 3-Minute AI Teardown of a \$307k/Month Seasonal Launch

With a single prompt chaining JieFeng MCP tools, AI analyzed a surging US seasonal launch (`cordless snow shovel`, 109 days live, 86 reviews, \$149.99, ~2,050 units / \$307,480/month) and uncovered what static tools miss:

- **Not an organic launch**: Caught 14 operational actions in 30 days — 80 days parked at \$259.99 to anchor strikethrough pricing, a -38.5% price cut + variation merge (`2 → 46` reviews), followed by two review wipes (`-10` and `-18`) and an emergency parent-ASIN switch.
- **24H PPC dayparting & 41.3% ad waste**: Detected 100% SP reliance (`SB=0`, `SBV=0`), peak PST `08:00–10:00` bidding vs. `00:00–04:00` shutoff, and 41.3% of top-30 ad traffic leaking into irrelevant terms (`electric throw` blankets, car mini blowers, branded `snow joe`).
- **2026 FBA break-even & clearance cliff**: Modeled exact 2026 FBA fee (`$17.48`) + 15% referral (`$22.50`) → **break-even TACoS is only `27.27%`**, and liquidating 1,000 leftover units at `$99.99` in February loses `-$13.60/unit`.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_2h_ad_heatmap.png" alt="24H 2-Hour Ad Dayparting Heatmap" />
      <p align="center"><em>24H (2-Hour Slot) PPC Dayparting Heatmap & Campaign Ranking</em></p>
    </td>
    <td width="50%" valign="top">
      <img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_profit_stress_test.png" alt="2026 FBA Profit Stress Test" />
      <p align="center"><em>Automated 2026 FBA Fee & Multi-TACoS Profit Stress Test</em></p>
    </td>
  </tr>
</table>

<details>
<summary><b>Click to view the 30-Day Competitor Operational Strategy Timeline (14 Detected Actions)</b></summary>
<br />
<img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_strategy_timeline.png" alt="30-Day Competitor Operational Strategy Timeline" width="760" />
</details>

---

## Quick Start (60 Seconds)

### Step 1: Get Your Free Endpoint & Key
Sign in for free at **[https://www.jiefengxp.com/mcp](https://www.jiefengxp.com/mcp)** (no purchase or credit card required). Your pre-configured Streamable HTTP endpoint and personal key are generated automatically.

### Step 2: Connect Your AI Client

<details open>
<summary><b>Claude Desktop / Cursor / Antigravity / Cherry Studio / Chatbox (Standard JSON)</b></summary>

```json
{
  "mcpServers": {
    "jiefeng-amazon-mcp": {
      "url": "https://www.jiefengxp.com/mcp/...",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```
> Copy the exact URL with your personal key directly from the **[MCP Console](https://www.jiefengxp.com/mcp)** (supports 1-click copy for 11+ clients including Claude Code, OpenAI Codex CLI, Doubao Desktop, ChatGPT Web, Coze, and OpenClaw).

</details>

<details>
<summary><b>Claude Code (CLI One-Liner)</b></summary>

```bash
claude mcp add --transport http jiefeng-amazon-mcp "https://www.jiefengxp.com/mcp/..." \
  --header "Authorization: Bearer YOUR_API_KEY"
```

</details>

### Step 3: Verify Connection (0 Credits)
Send this prompt to your AI assistant:

```text
Check my JieFeng MCP quota_status.
```

---

## Copy-Paste Prompts to Try Right Now

| Goal | Copy-Paste Prompt |
| :--- | :--- |
| **360° Competitor Teardown** | `Run a full teardown of US ASIN B07N7KFHVH: parent vs. child monthly sales split, top 20 traffic keywords, 30-day operational strategy events (price/title/image/variation changes), and parent PPC campaign structure.` |
| **24H Off-Peak PPC Bidding** | `Analyze the 24-hour ad timeline and top ad sponsors for US keyword "cordless snow shovel". Find the exact PST hours where top competitors run out of budget and build an off-peak dayparting bid table.` |
| **Multi-ASIN Keyword Gap + 250B ST** | `Compare my US ASIN B07N7KFHVH against B08N5WRWNW and B09V3KXJPB. Output shared core keywords, high-volume gap keywords I'm missing, irrelevant negative candidates, and a deduplicated 250-byte UTF-8 Search Terms string.` |
| **2026 FBA Margin Stress Test** | `Calculate 2026 FBA fees and net profit for US ASIN B0HHWRXXL9 at $149.99 (landed cost $60, 6% return rate) across 18% / 25% / 35% TACoS, and model the break-even TACoS and $99.99 clearance loss.` |
| **14-Site Global Arbitrage** | `Scan US bestseller B07N7KFHVH across all 13 other Amazon marketplaces (UK, DE, JP, CA, FR, IT, ES, AU, etc.) to identify white-space markets, local price gaps, and cross-border expansion opportunities.` |

---

## 68 Production Tools Across 6 Categories

| Category | Core Capabilities |
| :--- | :--- |
| **Product & Category Research** | Leaf category market size trends, YoY growth, 24-month seasonality, CR5/CR10 concentration, price-segment supply/demand mismatch, breakout product radar, and 14-site global arbitrage scanning. |
| **Keyword & ABA Intelligence** | Keyword weekly search volume & CPC overview, related keyword expansion, blue-ocean opportunity finder, ABA weekly trends, word frequency mining, and batch keyword lookup. |
| **Reverse ASIN & Competitor Matrix** | Reverse ASIN organic & sponsored keywords, 100% traffic attribution, 2–10 ASIN keyword gap comparison, variation sales/traffic split, and 30-day / monthly order trends. |
| **PPC Advertising & 24H Dayparting** | Parent-ASIN ad campaign & ad-group structure (`SP` / `SB` / `SBV` / `HR`), 24H hourly ad timeline & sponsor ranking, 2-hour rank tracking, and competitor budget-depletion window detection. |
| **Competitor Strategy & Market Vane** | Automated tracking of 7 operational actions (price cuts, deals, coupons, title/image diffs, new campaigns, variation merges/splits) with pre/post 7-day traffic & BSR impact, plus market volatility index. |
| **Zombie ASIN & 2026 FBA Profit** | High-review out-of-stock / unavailable ASIN discovery, legacy keyword demand verification, and localized 2026 FBA fee & net margin modeling. |

---

## 14 Official SOP Agent Skills

Download the official Skills bundle from the **[MCP Console](https://www.jiefengxp.com/mcp)** and trigger multi-tool workflows with a single `/` command:

| Slash Command | Scenario | What It Automates |
| :--- | :--- | :--- |
| `/jf-asin-autopsy` | Competitor Teardown | 360° ASIN analysis: variations, top keywords, strategy timeline & PPC campaigns |
| `/jf-blue-ocean-scout` | Product Research | Low-competition category vetting, low-review surging products & FBA margin check |
| `/jf-ad-dayparting` | PPC Optimization | 24H ad timeline & sponsor ranking to identify low-CPC off-peak bidding windows |
| `/jf-keyword-matrix` | Listing SEO | Multi-ASIN keyword gap matrix for title, bullets & 250-byte Search Terms |
| `/jf-aba-top3-monopoly` | Core Keywords | Extract ABA Top-3 clicked keywords and identify high-click/low-conversion gaps |
| `/jf-rank-drop-diagnosis` | Troubleshooting | Diagnose traffic/rank drops across market volatility, lost keywords & pricing |
| `/jf-zombie-revival` | Niche Recovery | Discover high-review out-of-stock ASINs with active legacy search demand |
| `/jf-global-arbitrage` | Global Expansion | Scan US bestsellers across 13 other Amazon marketplaces for white-space gaps |
| `/jf-profit-stress-test` | Margin Modeling | 2026 FBA fee & TACoS sensitivity matrix across peak/off-peak seasons |
| `/jf-brand-deep-dive` | Brand Analysis | Brand traffic quadrant, category share & cash-cow product line breakdown |
| `/jf-new-product-inventory` | Inventory Planning | Estimate initial FBA stock & capital based on comparable launch trajectories |
| `/jf-ppc-bid-planner` | PPC Architecture | Build a 30-day tiered campaign structure from category & surging keywords |
| `/jf-morning-watchlist` | Daily Briefing | Summarize rank movements & competitor alerts from your personal watchlist |
| `/jf-daily-anomaly-brief` | Market Radar | Track surging sales, price drops & operational events across categories |

---

## Free Quota & Zero-Friction Access

| Policy Item | Details |
| :--- | :--- |
| **Cost** | **Free to use upon sign-in** (Web Workbench + Chrome/Edge Extension + Amazon MCP) |
| **Monthly MCP Credits** | **30,000 free credits / month** (resets on the 1st of every month at 00:00) |
| **Weekly Cap** | **10,000 credits / week** (resets every Monday at 00:00) |
| **Credit Cost** | Typical calls: **1–5 credits**; `quota_status` & `marketplace_meta`: **0 credits** |
| **Failure Protection** | `NO_DATA` responses and API errors always cost **0 credits** |
| **Rate Limit & Isolation** | **40 req / min**, dedicated long-lived API key (never conflicts with web or browser extension sessions) |

---

## Related Ecosystem

- **Web Workbench**: [https://www.jiefengxp.com](https://www.jiefengxp.com) — Full visual dashboard for product research, keyword mining, 30-day strategy timelines & 2H ad heatmaps.
- **Browser Extension (Chrome / Edge)**: Search-page ASIN cards, overview bar, 7-in-1 product drawer, 1688 image sourcing & batch live rank checker (up to 200 keywords with real ZIP codes).
- **Help Center & Docs**: [https://www.jiefengxp.com/help](https://www.jiefengxp.com/help)

---

## Disclaimer

Estimated sales, traffic shares, and modeled metrics are calculated by JieFengXP from publicly available marketplace signals for research and operational reference only. JieFengXP (借风析品) is an independent third-party platform and is not affiliated with, sponsored by, or endorsed by Amazon.com, Inc.


---

<a id="jiefeng-amazon-mcp-zh"></a>

<div align="center">

# 借风析品 Amazon MCP 服务（JieFeng Amazon MCP）

**把覆盖 14 大亚马逊站点的 68 个专业数据工具与 14 套官方跨境 SOP 技能包，直接装进你的 AI 客户端。**

[![MCP 协议](https://img.shields.io/badge/协议-Streamable%20HTTP-0f766e?style=flat-square)](https://www.jiefengxp.com/mcp)
[![工具数量](https://img.shields.io/badge/专业工具-68%20个全链路接口-10b981?style=flat-square)](#-68-个全链路亚马逊数据工具)
[![技能包](https://img.shields.io/badge/官方%20SOP-14%20套斜杠技能-2563eb?style=flat-square)](#-14-套官方跨境-sop-技能包)
[![开放站点](https://img.shields.io/badge/开放站点-14%20大亚马逊站点-f59e0b?style=flat-square)](#-核心亮点)
[![免费额度](https://img.shields.io/badge/登录即免费-每月送%2030%2C000%20积分-16a34a?style=flat-square)](#-免费额度与速率说明)

**[English](https://github.com/hnnu09/jiefeng-amazon-mcp/blob/main/README.md)** | **简体中文** | **[免费获取 MCP 密钥](https://www.jiefengxp.com/mcp)** | **[借风析品工作台](https://www.jiefengxp.com)** | **[帮助中心](https://www.jiefengxp.com/help)**

<br />

<img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/mcp_overview.png" alt="借风析品 Amazon MCP 服务总览" width="820" />

</div>

---

## 为什么做借风析品 Amazon MCP？

做亚马逊选品、投广告和复盘竞品，每天最耗时间的不是做决策，而是来回切网页、导十来张 CSV、拼词缺口表、算 2026 FBA 阶梯费、手动扒竞品有没有半夜断广告或改标题合体。

**借风析品 Amazon MCP** 基于 `Streamable HTTP` 协议，免本地部署、免爬虫、免绑卡。只需 1 分钟接入 **Claude、Cursor、Antigravity、OpenAI Codex CLI、Cherry Studio、Chatbox、豆包桌面版、ChatGPT Web、扣子（Coze）、OpenClaw** 等 11+ 主流 AI 客户端，在对话框里说一句话，AI 就会自动串联真实市场接口，几分钟跑完过去 2 小时的分析工作流。

> **全系免费口径**：借风析品 **网页工作台、Chrome/Edge 随行插件、以及 Amazon MCP 服务** 全部**无需购买，登录即可免费使用**；MCP 全员每月免费赠送 **30,000 积分**（空结果与报错一律 0 扣分）。

---

## 核心亮点

- **14 大亚马逊站点全开放**：`US / UK / DE / JP / CA / FR / IT / ES / MX / IN / BR / AU / AE / SA`，无站点阉割。
- **68 个生产级数据工具**：66 个业务工具 + 2 个永久 0 积分元数据工具，打通 **类目选品、反查关键词、2 小时级排位追踪、父子变体拆解、30 天运营动作归因、24H 广告分时热力、断货僵尸品掘金、2026 FBA 利润压测**。
- **14 套官方跨境 SOP 技能包**：下载放入客户端后，输入 `/jf-asin-autopsy`、`/jf-ad-dayparting`、`/jf-profit-stress-test` 等斜杠指令，AI 自动按资深运营标准串联多接口输出结构化报告。
- **独立长效密钥、零冲突**：`40 次/分钟` 并发速率，多端并发调用**不影响网页工作台与浏览器随行插件的正常登录态**。

---

## 真实实战效果：AI + 借风 MCP 3 分钟拆穿 30.7 万美金冬季爆款

直接输入一个美站冬季无线除雪铲新品（上架 109 天、86 评、`$149.99`、月销 2,050 单 / `$307,480`），AI 自动调用借风 MCP 交叉拉取 30+ 接口，几分钟挖出静态插件根本看不到的硬真相：

1. **识破非白帽起量剧本**：自动捕获近 30 天 14 次运营动作——前 80 天死挂 `$259.99` 养划线价 → 降温前改标题首词换主图 → 直降 `-38.5%` + 合体借评（`2 → 46 评`）→ 遭遇平台两次清评（`-10` / `-18`）被迫紧急换父体 → 撤 Coupon 直降月省 `$1,230`。
2. **定位 2H 分时节律与 41.3% 广告漏血**：纯 SP 推流（`SB=0`、`SBV=0`），美西 `08:00–10:00` 满火力卡位、凌晨 `00:00–04:00` 熄火省钱；但大水库活动不否词，Top30 广告词里高达 `41.3%` 烧给了车载小风枪、电热毯（`electric throw`）和强垄断大牌词。
3. **拉出 2026 FBA 盈亏平衡与清仓生死线**：实测 FBA `$17.48` + 佣金 `$22.50` → 常规成本下**盈亏平衡 TACoS 仅 `27.27%`**；若 2 月雪停滞销 1,000 台砍到 `$99.99` 清仓，单件净亏 `-$13.60`（一把倒亏 9 万人民币）。

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_2h_ad_heatmap.png" alt="24小时广告分时投放热力矩阵" />
      <p align="center"><em>24H（2小时槽位）广告分时投放热力矩阵与活动排行</em></p>
    </td>
    <td width="50%" valign="top">
      <img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_profit_stress_test.png" alt="2026 FBA 三档 TACoS 利润压测表" />
      <p align="center"><em>AI 自动生成的 2026 FBA 阶梯费 × 三档 TACoS 利润压测表</em></p>
    </td>
  </tr>
</table>

<details>
<summary><b>点击展开：AI 捕获的近 30 天 14 次竞品运营策略时间轴实拍</b></summary>
<br />
<img src="https://raw.githubusercontent.com/hnnu09/jiefeng-amazon-mcp/main/assets/demo_strategy_timeline.png" alt="30天14次竞品运营策略时间轴" width="760" />
</details>

---

## 3 步极简接入（1 分钟上手）

### 第 1 步：免费获取专属 MCP 端点与密钥
登录借风析品官网 **[https://www.jiefengxp.com/mcp](https://www.jiefengxp.com/mcp)**（无需购买、无需绑卡），控制台会自动生成已填入您专属密钥的 `Streamable HTTP` 地址。

### 第 2 步：复制到任意 AI 客户端
控制台内置 **一键复制**（支持 Claude Code、Cursor、Antigravity、OpenAI Codex CLI、Claude Desktop、Cherry Studio、Chatbox、豆包桌面版、ChatGPT Web、扣子 Coze、OpenClaw）：

```json
{
  "mcpServers": {
    "jiefeng-amazon-mcp": {
      "url": "https://www.jiefengxp.com/mcp/...",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

### 第 3 步：0 积分连通测试
配置完成后，直接发给 AI 一句话：

```text
查一下借风 MCP 的 quota_status
```

返回剩余 30,000 积分即接入成功。

---

## 5 套拿来就用的实战 Prompt 模板（直接复制发给 AI）

1. **竞品 360° 深度解剖**
   > 拆解美站（US）竞品 B07N7KFHVH：查父体总月销与各子体分摊销量、Top 20 出单词、近 30 天改标题/换主图/调价/合体等运营策略动作，以及父体广告活动结构，指出它最明显的短板。
2. **24 小时广告错峰狙击**
   > 查美站（US）关键词 `cordless snow shovel` 的广告金主榜和 24 小时广告时间轴，找出头部竞品预算耗尽或明显降频的美西时段，输出一份中小卖家错峰竞价表。
3. **多竞品词缺口 + 250 字节 Search Terms 生成**
   > 把美站主品 B07N7KFHVH 对标 B08N5WRWNW、B09V3KXJPB：输出全部共有核心词、对手有流量但我未覆盖的机会词（附中文释义）、必须提前否定的高噪废词，并拼装一段去重且严格不超过 250 字节（UTF-8）的后台 Search Terms。
4. **2026 FBA 毛利与淡季清仓压测**
   > 按 2026 旺季 FBA 费率测算美站 B0HHWRXXL9 在 `$149.99`（落地成本 ¥400，退损 6%）下 TACoS 18% / 25% / 35% 的单件净利与盈亏平衡 TACoS，并测算淡季降价到 `$99.99` 清仓 1,000 台的亏损额。
5. **14 国跨站蓝海扫货**
   > 扫描美站爆款 B07N7KFHVH 在其余 13 个亚马逊站点的铺货空白、竞品评论门槛与本币价差，推荐最值得优先切入的 2 个增量站点。

---

## 68 个全链路亚马逊数据工具

| 能力模块 | 覆盖核心数据与功能 |
| :--- | :--- |
| **选品立项与类目研报** | 叶子类目 24 个月容量与 YoY 增速、季节性峰谷比、CR5/CR10 垄断度、价格带供需错配、爆款雷达、14 站跨国套利扫描 |
| **关键词挖掘与 ABA 趋势** | 单词周搜索量/CPC 建议竞价、精确/词组/广泛拓词、蓝海低竞筛词、ABA 周榜历史趋势、高频词根与批量词库体检 |
| **反查关键词与竞品对标** | 竞品前 3 页自然与广告词 100% 流量归因、2~10 款 ASIN 词池缺口矩阵、父子变体销量/流量拆解、30 天及月度订单走势 |
| **广告穿透与 24H 分时** | 父体 SP/SB/SBV/HR 广告活动与广告组结构、24H 分时广告时间轴与金主排行、2 小时级排位追踪、预算断档错峰识别 |
| **30 天策略复盘与风向标** | 自动识别 7 大运营动作（调价、秒杀、优惠券、改标题/主图、新广告、变体拆合）并量化前后 7 日成绩单，全站波动温度指数 |
| **断货掘金与 2026 FBA 算账** | 筛选高评不可售/变狗 404 僵尸品、核验遗留核心词当前真实热度、2026 分段 FBA 费与多情景净利测算 |

---

## 14 套官方跨境 SOP 技能包

在 **[MCP 控制台](https://www.jiefengxp.com/mcp)** 一键下载技能包，放入客户端对应目录后输入 `/` 斜杠指令即可直接生成结构化实战报告：

| 斜杠指令 | 适用场景 | 自动化报告内容 |
| :--- | :--- | :--- |
| `/jf-asin-autopsy` | 竞品拆解 | 竞品 ASIN 360° 深度解剖（变体、出单词、策略事件与广告） |
| `/jf-blue-ocean-scout` | 选品立项 | 细分蓝海类目评估、低评新品筛选与毛利测算 |
| `/jf-ad-dayparting` | 广告提效 | 结合 24H 广告时间轴与金主榜，生成分时错峰竞价表 |
| `/jf-keyword-matrix` | Listing 埋词 | 多竞品词缺口对比，输出高优先级埋词矩阵 |
| `/jf-aba-top3-monopoly` | 核心词攻防 | 锁定竞品 ABA 点击前三词，筛选高点击低转化的可突破词 |
| `/jf-rank-drop-diagnosis` | 异常急救 | 从大盘波动、掉词明细、收录曲线与调价记录定位掉流原因 |
| `/jf-zombie-revival` | 痛点捡漏 | 筛选非大牌高评断货款，核验遗留词热度与承接毛利 |
| `/jf-global-arbitrage` | 全球拓展 | 扫描美站爆款在 14 站的铺货空白、本币价差与跨站毛利 |
| `/jf-profit-stress-test` | 利润测算 | 按淡旺季与多档售价 × TACoS 矩阵测算 2026 FBA 盈亏平衡线 |
| `/jf-brand-deep-dive` | 品牌洞察 | 标杆品牌流量四象限、类目市占率与现金牛产品线拆解 |
| `/jf-new-product-inventory` | 备货规划 | 参考同类新品起量斜率与变体配比，测算首批 FBA 备货与资金 |
| `/jf-ppc-bid-planner` | PPC 架构 | 组合类目词库、关联拓词与飙升词，搭建前 30 天分级广告架构 |
| `/jf-morning-watchlist` | 专属早报 | 读取个人监控与收藏夹，生成每日排名掉位与竞品异动简报 |
| `/jf-daily-anomaly-brief` | 市场雷达 | 扫描销量飙升、降价与爆款榜，追溯异动背后的运营动作 |

---

## 免费额度与速率说明

| 权益项目 | 说明 |
| :--- | :--- |
| **使用门槛** | **无需购买，登录借风析品官网即可免费使用**（网页工作台 + 随行插件 + MCP） |
| **每月免费额度** | **30,000 积分 / 月**（每月 1 日 00:00 自动重置） |
| **每周上限** | **10,000 积分 / 周**（每周一 00:00 自动重置） |
| **单次消耗** | 常规业务工具 **1~5 积分/次**；`quota_status` / `marketplace_meta` 永久 **0 积分** |
| **异常保护** | **空结果（NO_DATA）与报错一律 0 扣分** |
| **并发与隔离** | **40 次 / 分钟**，独立长效密钥，与网页及浏览器插件登录态完全隔离 |

---

> **合规声明**：站内带「估」及估算类指标由借风析品基于公开市场信息经自研算法测算，仅供选品与运营参考，不代表亚马逊官方真实数据；借风析品为独立第三方平台，与 Amazon.com, Inc. 无任何隶属或授权关系。
