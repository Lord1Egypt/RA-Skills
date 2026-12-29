---
name: yt-datahub
slug: yt-datahub
displayName: YouTube 数据助手
version: 1.0.0
description: YouTube 多能力数据编排工具。五种配方一键直达：单视频详情（可选带字幕）、频道资料+作品列表、关键词搜索、视频评论、单视频全量 overview（详情+评论+字幕）。当用户围绕一个视频或频道要多种数据、不想逐个调用单能力时使用。触发词：YouTube 数据助手、视频全量数据、视频详情加评论、yt datahub、视频 overview、字幕抓取。数据走本地 8084 适配层（已登录 YouTube 的采集节点），免登录 token、不扣点数。
---

# YouTube 数据助手 Skill（yt-datahub）

五种配方（复刻 youtube-insight-suite 编排思路）：
`detail` / `channel` / `search` / `comments` / `overview`。

## 前置条件

本地 8084 服务已启动且带 `/api/yt/*` 适配层（`app/routers/yt_local_api.py`），
至少一个已登录 YouTube 的采集节点在线（管理端已设「境外专属」）。

## 使用

```bash
node cli.js --recipe detail   --video-id <ID> [--include-captions] [--caption-language zh]
node cli.js --recipe channel  --channel "@handle" [--tab videos] [--limit 30]
node cli.js --recipe search   --keyword "AI" [--limit 20]
node cli.js --recipe comments --video-id <ID> [--limit 20]
node cli.js --recipe overview --video-id <ID> [--limit 20]
```

## 参数

| 参数 | 说明 |
|---|---|
| `--recipe` | detail / channel / search / comments / overview（必填） |
| `--video-id` | 目标视频 ID（detail/comments/overview 需要） |
| `--channel` / `--keyword` | channel / search 配方输入 |
| `--tab` | channel 配方作品标签页，默认 videos |
| `--limit` | 条数，默认 20 |
| `--include-captions` / `--caption-language` | detail 配方追加字幕抓取 |
| `--csv` / `--array-path` | 导出 CSV（多源结果需显式点路径，如 `search.videos`） |
| `--base-url` / `--timeout` | 适配层地址（默认 `http://127.0.0.1:8084`）/ 单请求超时（默认 120s） |

## 输出

`{ok, recipe, source, detail?, captions?, channel?, videos?, search?, comments?}`，
子结果结构同对应单能力接口。字幕缺失（`error: no_captions`）是正常业务结果，
不拉低整体 ok；`--recipe overview` 的 captions 默认返回 json 格式轨道文本。

## 与其它包的关系（查重说明）

- 单能力直达：`yt-collect`（详情）/ `yt-search` / `yt-channel`（频道）/ `yt-comments`。
- 本包价值 = 多源一次编排（尤其 overview 一次拿详情+评论+字幕）。
- 相关视频（related）插件未捕获，暂不支持。
- `skills_new/ytlocal-datahub`、`ytlocal-insight` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
