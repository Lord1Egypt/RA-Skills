---
name: shuita-ai-relay
description: 查询 AI API 中转站（Claude、OpenAI、Gemini、Grok、DeepSeek 等）的 100 分实测评分、7 日可用率与首字延迟、实扣倍率偏差、隐藏提示词占比、按模型到手价及月度费用对比（水獭 shuita.xyz/relay）。适用于选站、查口碑、算月账和对比中转与官方订阅。
license: MIT
metadata:
  homepage: https://shuita.xyz/relay
  mcp: ai-relay-mcp
---

# 水獭 AI 中转站实测比价（shuita.xyz/relay）

水獭中转站频道（[shuita.xyz/relay](https://shuita.xyz/relay)）持续监测主流 AI API 中转站，每小时自动采集各站公开分组倍率与模型标价，并用自购 API Key 从海外节点每小时发一次真实流式请求，记录 7 日成功率、中位/P90 首字延迟、实际扣费倍率偏差与隐藏提示词多计 Token 情况，输出 100 分固定锚点综合评分。

## 适用场景

- 筛选适合 Claude Code、Codex、Cursor、Gemini CLI 等工具的 API 中转站（按综合分、到手价、稳定性、首字速度、国内直连、支付宝/微信、开票、退款、无隐藏提示词过滤）。
- 查某家中转站的实测真账：是否暗中多扣倍率、是否注入几千 Token 隐藏系统提示词、`tools` 调用是否完整透传、近 14 天有无调价。
- 按模型横比每百万 Token 人民币到手价与官方基准价折扣。
- 按月度 Token 用量与缓存命中率，对比「官方 API 直连 vs 实测中转站 vs 官方订阅」谁更省钱。
- 注：本技能仅提供客观实测行情与费用核算，不代表对任何第三方中转站的担保或背书。

## 数据获取

优先调用本地已挂载的 `ai-relay`（`ai-relay-mcp`）工具；未配置 MCP 时直接读取公开网页。

### 1. MCP 工具（首选）

| 工具名 | 作用 |
| :--- | :--- |
| `list_relays` | 按综合推荐分、到手价、7 日成功率、首字延迟或交易条件（国内直连、支付宝/微信、开票、退款、无隐藏提示词、起充上限）筛选排行榜 |
| `get_relay_detail` | 查询单家中转站的五维评分拆解、实扣倍率偏差、隐藏提示词占比、水獭 `tools` 纯度测试、分组报价与近 14 天调价 |
| `compare_model_prices` | 按模型名横向对比各中转站每百万 Token 到手价、相对官价折扣与实测输入价 |
| `list_models` | 列出收录的 29 个主流模型、官方 API 基准价与全网中转最低价 |
| `estimate_monthly_cost` | 按月度输入/缓存命中/输出 Token 用量，一次性估算官方 API、中转站与卡网官方订阅月花费 |
| `get_recent_rate_changes` | 查询中转站频道概况与近 14 天分组倍率涨跌异动 |

### 2. 公开网页（无 MCP 时读取）

- **中转站主榜**：`https://shuita.xyz/relay`
- **分厂商榜**：`/relay/c/claude`、`/relay/c/gpt`、`/relay/c/gemini`、`/relay/c/grok`、`/relay/c/cn`
- **单站实测档案**：`https://shuita.xyz/relay/<slug>`
- **单模型比价**：`https://shuita.xyz/relay/model/<model-slug>`
- **交互式月度费用换算**：`https://shuita.xyz/relay/calc`
- **自带 Key 在线自测**：`https://shuita.xyz/bench`（测速度、隐藏提示词、Thinking 签名与水獭图，Key 不经 AI 上下文）

## 回答口径与风险提示准则

1. **实测与标称分开说**：优先报 100 分综合评分、档位（优选 ≥76 / 良好 60–75 / 一般 ≤59 / 观察中）及实测分组到手价（¥/刀）；福利/试用低价分组不代表常规使用价格。
2. **如实点明计费与纯度隐患**：若站点存在实扣高于标称 >15%、混池或固定附带隐藏提示词（如多计 4k–18k input token）或触发红线封顶（`score_cap`），必须如实提醒，不可只报低倍率。
3. **预付款风险提醒**：用户准备选站或充值时，顺带提醒中转站余额属预付款，建议先小额充值，避免在请求中发送敏感密钥或客户机密数据。
4. **绝不索要用户 API Key**：如需对用户自己的中转站做现测，引导至 [shuita.xyz/bench](https://shuita.xyz/bench) 或 VS Code 插件 RelayBench，绝不让用户在对话里粘贴真实 API Key。
5. **附核验链接与更新时间**：回答中注明数据更新时间并附上对应的水獭核验页链接（如 `https://shuita.xyz/relay/<slug>`）。
