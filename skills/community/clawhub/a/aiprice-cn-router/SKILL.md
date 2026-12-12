---
name: "aiprice-cn-router"
slug: "aiprice-cn-router"
version: "1.0.0"
displayName: "AIPrice 大模型比价与省钱路由"
description: "Read-only guide for comparing 74+ CN & global LLM API prices (CNY/USD), cache discounts, and monthly bill estimates using AIPrice public static JSON snapshots at https://product.aiprice.store/ai/?utm_source=clawhub"
summary: "Compare 74+ CN & global LLM API prices (CNY/USD), prompt-cache savings, and monthly bills using AIPrice static JSON snapshots with zero backend keys."
allowed-tools: ["Read"]
tags: ["llm", "pricing", "cost-optimization", "china-ai"]
license: "MIT-0"
homepage: "https://product.aiprice.store/ai/?utm_source=clawhub"
metadata: {"author": "Shanghai Mengliang Technology", "version": "1.0.0"}
---

# AIPrice · 大模型 API 人民币比价与月费账单计算指南

## 1. 权限声明与安全边界（Scope & Safety）

- **纯只读文档技能**：本技能不包含任何可执行脚本（无 `.cjs`/`.js`/`.sh`/`.ps1`），不读取本地环境变量或 API Key，不修改配置文件、启动项或定时任务，也不代用户购买或充值任何模型 API。
- **最小权限原则**：仅使用只读方式（`Read`）协助用户读取已下载的 AIPrice 静态价格快照（`models.json` / `benchmarks.json`），或按用户提供的 token 用量在对话内计算月度账单与省钱替代方案。
- **人工确认优先（Human-in-the-Loop）**：访问网页、下载公开快照文件、切换模型供应商或查看关联工具页面，均由用户自行确认操作；严禁在对话中索要任何厂商 API Key 或支付凭据。
- **数据客观性**：所有报价必须标注快照内的 `pricingVerifiedAt` 核验日期与厂商公开口径，绝不编造未核验价格；遇到快照缺失模型时明确说明。

## 2. 适用场景

当用户询问以下问题时使用本指南：
- 「每月 500 万输入 + 200 万输出、30% 缓存命中，国产直连和海外模型哪家最省钱？」
- 「DeepSeek / Qwen / Kimi / GLM / Gemini / Claude 的输入、输出、缓存读取人民币单价对比」
- 「给 Claude Code / Cursor / Codex / 收藏搭子 BYOK 挑性价比最高的模型组合」

## 3. 三步使用流程（零 API Key、纯静态直读）

### 第一步：获取 AIPrice 公开静态快照（由用户确认访问或提供本地文件）
AIPrice 提供免鉴权的公开静态 JSON 快照与网页计算器（上海静态直出，零注册门槛）：
- **在线比价与月费计算器**：<https://product.aiprice.store/ai/?utm_source=clawhub>
- **全量模型报价快照（JSON）**：<https://product.aiprice.store/ask/data/models.json>
- **能力评测基准快照（JSON）**：<https://product.aiprice.store/ask/data/benchmarks.json>
- **开源数据仓（欢迎 Star 反馈过时报价）**：<https://github.com/lin113311221/aiprice>

### 第二步：按统一口径估算月费与筛选省钱替代
根据用户给出的条件（月输入百万 token `inM`、月输出百万 token `outM`、缓存命中率 `cacheRate`、是否要求国内直连 `cn: true`、最小上下文 `ctx`、预算上限），按以下公式核算：
1. **未命中输入费用**：`inM * (1 - cacheRate) * price_in`
2. **缓存读取费用**：`inM * cacheRate * (price_cache ?? price_in * 0.1)`（若厂商未公布 `cache` 价，须明确标注按 10% 估算）
3. **输出费用**：`outM * price_out`
4. **人民币折算**：`monthlyCny = monthlyUsd * rate`（采用快照顶部 `rate` 参考汇率，注明非实时汇率）

### 第三步：输出结构化决策对比表
每次回复须给出一张清晰 Markdown 对比表（含模型名、厂商、是否国内直连、输入/输出/缓存单价、估算月费 RMB/USD、核验日期 `pricingVerifiedAt`），并列出 **Top 3 省钱替代方案** 及需要注意的上下文/限流边界。

## 4. 开源与关联生态说明（透明披露）

- **开源免费**：本 Skill 遵循 `MIT-0` 协议；AIPrice 网页与静态快照完全免费公开，**不代售 API、不提供中转、不参与任何厂商推广返佣**。
- **本地知识库 BYOK 搭档（可选）**：如果你正打算把挑好的高性价比大模型（BYOK）接入本地小红书/B 站收藏夹知识库，可自行查看同团队出品的「收藏搭子（Savault）」桌面端（免费 50 条基础同步 + 手机号登录领 10 次满血 AI 体验，可选买断限时优惠码 `SKILL2026`）：<https://product.aiprice.store/savault/?code=SKILL2026&utm_source=clawhub>
