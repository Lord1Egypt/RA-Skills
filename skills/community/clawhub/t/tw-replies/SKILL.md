---
name: tw-replies
slug: tw-replies
displayName: X/Twitter 评论洞察与楼中楼
version: 1.0.0
description: X/Twitter（Twitter）评论洞察与楼中楼回复工具。两种模式：insights 模式拉取一条推文的多页一级评论，输出主题痛点、高频提问、标签提及与互动统计；replies 模式指定评论 ID 展开该楼的子回复。当用户要分析推文评论区反馈、挖掘用户需求/痛点、看某条评论下面大家怎么回时使用。触发词：推特评论分析、评论区洞察、X 需求挖掘、twitter replies、评论楼中楼。数据走本地 8084 适配层（已登录 X 的采集节点），免登录 token、不扣点数。
---

# X/Twitter 评论洞察 Skill（tw-replies）

两种模式：
- **insights**：拉取多页一级评论（最多 5 页），输出 `insights:{total, avg_likes, question_count, top_hashtags, top_mentions, questions}`。
- **replies**：指定 `--comment-id` 展开该楼的子回复。适配层会先 page 采到目标楼、再 expand 到
  `has_more=false`，最后自动结束会话。注意：X 折叠回复未暴露 show-more token 时子回复可能为 0
  （数据源限制），此时 `ok=true` 但 `comments` 为空。

## 前置条件

本地 8084 服务已启动且带 `/api/tw/*` 适配层，至少一个已登录 X/Twitter 的采集节点
在线（管理端已设「境外专属」）。适配层默认仅允许本机调用。

## 使用

```bash
# 洞察模式
node cli.js --url "https://x.com/OpenAI/status/2132557293476823050"
node cli.js --url "..." --pages 2 --max-comments 60
# 楼中楼模式
node cli.js --url "..." --comment-id 2132558956178579656
# 导出 CSV
node cli.js --url "..." --csv comments.csv
```

## 参数

| 参数 | 说明 |
|---|---|
| `--url` / `--tweet-id` | 推文链接或数字 ID（与 `--cursor` 三选一） |
| `--comment-id` | 指定后走楼中楼模式 |
| `--cursor` | 会话续页（上次返回的 session_id，复用已探测会话） |
| `--pages` | 洞察模式页数 1-5，默认 1 |
| `--max-comments` | 洞察模式最多评论数，默认 40 |
| `--limit` | 楼中楼模式相关页参数，默认 20 |
| `--csv` + `--array-path` | 导出 CSV（数组字段 `comments`） |
| `--base-url` / `--timeout` | 适配层地址（默认 `http://127.0.0.1:8084`）/ 超时（默认 600s） |

## 输出

- insights：`{ok, session_id, mode:"insights", comment_total, comments:[...], insights:{...}}`
- replies：`{ok, session_id, mode:"replies", comment_id, comments:[...], finished:true}`

## 与其它包的关系（查重说明）

- 只采评论列表不要分析 → `tw-comments`；本包是评论会话 + 分析/楼中楼编排。
- `skills_new/twlocal-*` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
