---
name: tw-datahub
slug: tw-datahub
displayName: Twitter/X 数据助手
version: 1.0.0
description: Twitter/X（Twitter）多能力数据助手。一个入口六种配方：tweet 单条推文详情（可带评论）、user 用户资料+作品列表、search 关键词搜索、comments 评论采集、trends 趋势榜、overview 综合报告（推文+评论+洞察 或 搜索+舆情聚合）。当用户要一次性拿某条推文/某个账号/某关键词的完整数据视图，或不确定用哪个单项 skill 时使用。触发词：推特数据助手、X 数据面板、twitter datahub、推文综合报告。数据走本地 8084 适配层（已登录 X 的采集节点），免登录 token、不扣点数。
---

# Twitter/X 数据助手 Skill（tw-datahub）

六种配方（多能力编排入口，端点均为本地 8084 适配层 `/api/tw/*`）：

| 配方 | 参数 | 说明 |
|---|---|---|
| `tweet` | `--url`/`--tweet-id` `--include-comments` `--analyze` | 单条推文详情（可带评论） |
| `user` | `--username` `--tab tweets/with_replies/media` | 用户资料 + 作品列表 |
| `search` | `--keyword` `--mode top/latest/media/video/user` | 关键词搜索 |
| `comments` | `--url`/`--tweet-id`/`--cursor` `--analyze` | 评论采集（会话，游标续页） |
| `trends` | `--limit` | 趋势榜（探索页实时数据） |
| `overview` | `--url` 或 `--keyword` `--pages` `--limit` | 综合报告：推文+评论+洞察 / 搜索+舆情聚合 |

## 前置条件

本地 8084 服务已启动且带 `/api/tw/*` 适配层，至少一个已登录 X/Twitter 的采集节点
在线（管理端已设「境外专属」）。适配层默认仅允许本机调用。

## 使用

```bash
node cli.js --recipe tweet --url "https://x.com/OpenAI/status/2132557293476823050" --include-comments
node cli.js --recipe user --username elonmusk --limit 20
node cli.js --recipe search --keyword "AI" --mode top --limit 20
node cli.js --recipe trends
node cli.js --recipe overview --keyword "OpenAI"
node cli.js --recipe search --keyword "AI" --csv out.csv --array-path search.tweets
```

## 参数

| 参数 | 说明 |
|---|---|
| `--recipe` | 必填，六选一 |
| `--limit` | 每源条数 1-100，默认 20 |
| `--pages` | overview 内 insights 页数 1-5，默认 1 |
| `--include-comments` / `--analyze` | tweet/comments 配方附带评论/情感分析 |
| `--delay` | 多源请求间隔秒数，默认 0.3 |
| `--csv` + `--array-path` | 导出 CSV（点路径取数组，如 `search.tweets`；overview 多源必须显式指定） |
| `--base-url` / `--timeout` | 适配层地址（默认 `http://127.0.0.1:8084`）/ 超时（默认 120s，overview 自动 300s） |

## 输出

`{ok, recipe, source, tweet|user|search|comments|trends|insights|aggregate:{...}}`。
整体 `ok` = 所有子结果都成功；单源失败时完整 report 仍会输出便于排查。

## 与其它包的关系（查重说明）

- 单项直达请用正式包：`tw-collect`（推文）、`tw-search`（搜索）、`tw-comments`（评论）、`tw-user`（用户主页）；
  舆情聚合用 `tw-aggregate`、榜单用 `tw-rank`、评论分析用 `tw-replies`。
- 本包价值 = trends/overview 编排 + 单入口；`skills_new/twlocal-*` 的 Python 版本与本包功能重复，
  本包为 cli.js 正式结构版。
