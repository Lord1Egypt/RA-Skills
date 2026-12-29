---
name: tw-aggregate
slug: tw-aggregate
displayName: X/Twitter 舆论聚合采集
version: 1.0.0
description: X/Twitter（Twitter）舆论聚合采集工具。输入一个关键词，一次产出完整舆情视图：热门推文 + 最新推文 + 作者影响力榜 + 话题标签 + @提及账号 + 互动汇总（去重合并）。当用户要监控品牌/产品舆情、追踪话题声量、做竞品或事件传播分析时使用。触发词：Twitter 舆论采集、X 舆情、话题声量、推特舆情监控、twitter aggregate、传播分析。数据走本地 8084 适配层（已登录 X 的采集节点），免登录 token、不扣点数。
---

# X/Twitter 舆论聚合 Skill（tw-aggregate）

围绕一个关键词，一次产出：热门推文 + 最新推文 + 作者榜 + 话题标签 + @提及 + 互动汇总的舆情视图。
适配层内部并发执行 tw_search(top) + tw_search(latest) 两个采集任务并按推文 ID 去重聚合。

## 前置条件

本地 8084 服务已启动且带 `/api/tw/*` 适配层（`app/routers/tw_local_api.py`），
并且至少一个已登录 X/Twitter 的采集节点在线（管理端已设「境外专属」）。
适配层默认仅允许本机调用。

## 使用

```bash
node cli.js --keyword "OpenAI"
node cli.js --keyword "iPhone 17" --limit 40
node cli.js --keyword "OpenAI" --limit 30 --csv top_tweets.csv --array-path top_tweets
```

## 参数

| 参数 | 说明 |
|---|---|
| `--keyword` | 关键词（必填，支持 X 搜索语法） |
| `--limit` | 聚合样本量 5-100，默认 20（热门取 limit，最新取约一半） |
| `--csv` + `--array-path` | 导出 CSV（默认 `top_tweets`；也可 `latest_tweets` / `authors`） |
| `--base-url` | 本地适配层地址，默认 `http://127.0.0.1:8084`（或 `TWLOCAL_BASE_URL` 环境变量） |
| `--timeout` | 请求超时秒数，默认 240 |

## 输出

`{ok, keyword, summary:{total_unique_tweets, top_count, latest_count, total_engagement, total_likes, total_retweets, total_views, author_count, top_hashtags, top_mentions}, top_tweets:[按互动降序], latest_tweets:[最新], authors:[{screen_name,nickname,followers,verified,tweets,engagement,...}], hashtags, mentions, has_more:{top,latest}, charged}`。

## 与其它包的关系（查重说明）

- 单项查询请用正式包：推文详情 `tw-collect`、评论 `tw-comments`、关键词搜索 `tw-search`、用户主页 `tw-user`。
- 本包是聚合编排（tw_search × 2 + 去重统计），上游复刻 clawhub twitter-aggregate-scraper。
- `skills_new/twlocal-*` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
