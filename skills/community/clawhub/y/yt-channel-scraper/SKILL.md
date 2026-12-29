---
name: yt-channel-scraper
slug: yt-channel-scraper
displayName: YouTube 频道数据采集
version: 1.0.0
description: YouTube 频道数据全场景采集工具。输入频道 ID / @handle / 频道链接（可批量多个），一次产出频道资料 + 视频 / Shorts / 帖子三个标签页的作品列表；也支持按关键词搜索频道。当用户要盘点一个 YouTube 频道的内容矩阵、做竞品频道分析、批量抓多个频道视频清单时使用。触发词：YouTube 频道采集、YT 频道分析、youtube channel scraper、频道视频列表、竞品频道盘点。数据走本地 8084 适配层（已登录 YouTube 的采集节点），免登录 token、不扣点数。
---

# YouTube 频道数据采集 Skill（yt-channel-scraper）

全场景频道采集（复刻 youtube-aggregate-scraper）：频道资料 + videos / shorts / posts
三标签页作品列表，支持批量多频道串行采集。

## 前置条件

本地 8084 服务已启动且带 `/api/yt/*` 适配层（`app/routers/yt_local_api.py`），
至少一个已登录 YouTube 的采集节点在线（管理端已设「境外专属」）。

## 使用

```bash
node cli.js --channel UCxxxx --mode videos
node cli.js --channel "@handle" --mode all --limit 30
node cli.js --channel "https://www.youtube.com/@x" --mode posts --csv posts.csv
node cli.js --search-keyword "tech review" --mode search
```

## 参数

| 参数 | 说明 |
|---|---|
| `--channel` | 频道 ID / @handle / URL，逗号分隔可批量 |
| `--mode` | all（资料+三标签页，默认）/ videos / shorts / posts / search |
| `--search-keyword` | mode=search 时的关键词 |
| `--limit` | 每标签页条数，默认 30 |
| `--csv` | 导出 CSV（all/videos 模式汇总各频道视频，含 channel_input 列） |
| `--base-url` / `--timeout` | 适配层地址（默认 `http://127.0.0.1:8084`）/ 单请求超时（默认 120s） |

## 输出

`{ok, mode, channels:[{input, info:{...频道资料}, videos:{videos:[...]}, shorts:{...}, posts:{...}}]}`。
整体 `ok` = 所有已请求子结果都成功。

## 与其它包的关系（查重说明）

- 单标签页直达请用 `yt-channel`（等价于本包 --mode videos 单频道）；本包价值 = 资料+三标签页
  一次拿全 + 多频道批量。
- 单条视频详情 `yt-collect`、关键词搜索 `yt-search`、评论 `yt-comments`。
- `skills_new/ytlocal-*` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
