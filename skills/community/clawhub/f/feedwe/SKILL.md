---
name: feedwe
description: >-
  FeedWe 公众号/小红书/抖音/微博/Twitter/视频号全网内容实时监控。Query and summarize the
  user's real-time multi-platform monitored feeds from FeedWe (WeChat Official Accounts /
  微信公众号, Xiaohongshu / RedNote / 小红书, Douyin / 抖音, Weibo / 微博, Twitter / X,
  WeChat Channels / 微信视频号, and more). Use when the user asks for daily briefings
  (每日晨报), competitor watch / monitoring (竞品追踪), topic searches across subscribed
  creators, listing monitored sources/groups, or reading the full text of a monitored
  WeChat article.
license: MIT
homepage: https://feedwe.top/ai
metadata:
  author: FeedWe
  version: "1.1.0"
---

# FeedWe 公众号/小红书/抖音/微博/Twitter/视频号全网内容实时监控

让 AI 助手实时读取你在 [FeedWe](https://feedwe.top) 监控的 **微信公众号、小红书、抖音、微博、Twitter (X)、微信视频号** 等全网多平台创作者动态（持续扩展中），用于撰写每日情报晨报、竞品追踪、关键词检索与公众号长文精读。

## 凭据配置

脚本会按以下优先级自动读取 API Key（在 https://feedwe.top/api-keys 免费生成，注册即送 3 天试用）：

1. 环境变量 `FEEDWE_API_KEY`
2. 本技能目录内的 `config.json`（`{ "apiKey": "fw_..." }`，下载个人版 ZIP 时已自动预填）
3. 本技能目录内的 `.env`（`FEEDWE_API_KEY=fw_...`）

如果未配置密钥，请提示用户前往 `https://feedwe.top/api-keys` 生成密钥并设置 `FEEDWE_API_KEY`，或重新下载个人专属 Skill 压缩包。

## 核心指令（优先使用内置零依赖脚本）

内置脚本 `scripts/feedwe.mjs` 仅依赖 Node.js 18+ 原生 `fetch`，无需安装任何 npm 包：

```bash
# 0. 检查 API Key 连通性与各平台活跃监控源统计（首次使用推荐）
node scripts/feedwe.mjs status

# 1. 查看已监控的多平台来源与自定义分组
node scripts/feedwe.mjs sources [--platform WECHAT,X] [--group AI资讯]

# 2. 一键打包最近 N 小时跨平台资料包（含北京时间窗口与各平台条数统计，自动翻页最多 100 条）
node scripts/feedwe.mjs digest [--hours 24] [--group AI资讯] [--platform WECHAT,X,XIAOHONGSHU] [--source-name 账号名] [--max 50] [--max-snippet 400]

# 3. 拉取最新跨平台内容（JSON 输出，支持直接按 --source-name 模糊匹配账号名）
node scripts/feedwe.mjs latest [--hours 24] [--group AI资讯] [--source-name 账号名] [--limit 20]

# 4. 按关键词检索全网已监控内容的标题、摘要与正文
node scripts/feedwe.mjs search "关键词" [--hours 72] [--platform WECHAT,X] [--limit 20]

# 5. 按需拉取单篇或批量（最多 5 篇）微信公众号完整正文（HTML 自动转干净纯文本省 Token）
node scripts/feedwe.mjs article --id ARTICLE_ID [--max-chars 12000]
node scripts/feedwe.mjs article --ids ID1,ID2,ID3 [--max-chars 16000]
```

### 无 Node.js 环境时的纯 `curl` 备选

如果当前环境没有 Node.js，也可以直接用 `curl` 请求开放接口（完整参数见 `references/api.md`）：

```bash
# 列出监控来源与分组
curl -sS "https://feedwe.top/api/v1/sources" -H "x-api-key: $FEEDWE_API_KEY"

# 拉取全网多平台最新内容（支持 platform, group, q, since, limit, cursor）
curl -sS "https://feedwe.top/api/v1/contents?limit=30" -H "x-api-key: $FEEDWE_API_KEY"

# 按需获取单篇公众号文章详情
curl -sS "https://feedwe.top/api/v1/articles/detail?id=ARTICLE_ID" -H "x-api-key: $FEEDWE_API_KEY"
```

## 推荐工作流

### 场景 A：生成每日情报晨报
1. 先执行 `node scripts/feedwe.mjs digest --hours 24`（若用户指定了分组或平台，加上 `--group` / `--platform`）。
2. 如发现 1~3 篇特别关键的微信公众号文章仅包含标题与摘要，再调用 `node scripts/feedwe.mjs article --id <id>` 补充精读正文。
3. 输出结构化中文晨报：
   - **【今日 Top 3 核心信号】**：每条 1~2 句话讲清事实与影响。
   - **【分主题 / 分组速览】**：合并跨平台重复信息，标明平台与来源账号。
   - **【值得深读原文】**：附带原始可点击链接。

### 场景 B：竞品与行业动态追踪
1. 先调用 `node scripts/feedwe.mjs sources` 确认用户是否有竞品相关分组或账号。
2. 按分组或关键词调用 `digest` / `search` 拉取最近 72 小时或 7 天动态。
3. 按「产品/功能更新」「营销与定价动作」「舆情/核心观点」「可执行建议」四个维度汇总，每条结论必须附出处链接。

## 注意事项
- 严禁把用户的 `FEEDWE_API_KEY` 明文打印或包含在对外分享的内容中。
- 仅在用户明确要求精读某篇公众号文章时再调用 `article`，避免一次性批量拉取过多全文导致上下文溢出。
