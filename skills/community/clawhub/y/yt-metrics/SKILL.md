---
name: yt-metrics
slug: yt-metrics
displayName: YouTube 视频指标抓取
version: 1.0.0
description: YouTube 关键词视频指标抓取工具。按关键词搜索视频后逐条打开详情页，汇总播放量、点赞、评论数、时长、发布日期等指标，可导出 CSV。当用户要做某个话题下的视频数据对比、竞品视频表现盘点、选题热度量化时使用。触发词：YouTube 视频指标、视频数据对比、youtube metrics、播放量抓取、视频表现分析。数据走本地 8084 适配层（已登录 YouTube 的采集节点），免登录 token、不扣点数。
---

# YouTube 视频指标抓取 Skill（yt-metrics）

关键词搜索 + 逐条详情聚合（复刻 youtube-api-skill 的 metrics 流程）。

## 前置条件

本地 8084 服务已启动且带 `/api/yt/*` 适配层（`app/routers/yt_local_api.py`），
至少一个已登录 YouTube 的采集节点在线（管理端已设「境外专属」）。

## 使用

```bash
node cli.js --keyword "AI news" --limit 10
node cli.js --keyword "unboxing" --upload-date week --limit 20 --csv metrics.csv
```

## 参数

| 参数 | 说明 |
|---|---|
| `--keyword` | 搜索关键词（必填） |
| `--upload-date` | hour / today / week / month / year，默认不过滤 |
| `--limit` | 抓详情的视频数，默认 10（最大 50） |
| `--delay` | 相邻详情请求间隔秒数，默认 0.4 |
| `--csv` | 导出 CSV（metrics 数组） |
| `--base-url` / `--timeout` | 适配层地址（默认 `http://127.0.0.1:8084`）/ 单请求超时（默认 120s） |

## 输出

`{ok, keyword, count, metrics:[{video_id, title, ...搜索字段, view_count, length_seconds,
likes, comment_count, publish_date, description(截断200字), detail_ok}]}`。

单条详情失败不中断整体，`detail_ok=false` 标记；点赞/评论数若 player 接口不返回则为 null。

## 与其它包的关系（查重说明）

- 只要搜索列表不要指标 → `yt-search`；单视频全量（详情+评论+字幕）→ `yt-datahub --recipe overview`。
- 本包价值 = 搜索结果批量补齐详情指标 + CSV 对比表。
- `skills_new/ytlocal-metrics` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
