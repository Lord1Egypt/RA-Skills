# YouTube 公开数据工具

调用 `mcp__ai_tool_center__collect_overseas`，顶层传 `command` 和 `request`。优先读取 `structuredContent`，没有时解析 JSON 文本。核对 MCP 层 `isError` 与业务层 `success=true`、`code=200`，再读取本次命令对应的 `data` 字段。

| 工作 | command | request 首次请求字段 |
| --- | --- | --- |
| 按关键词搜索 | `search_social_posts` | `platform: "youtube"`、`keyword` |
| 单条视频详情 | `get_social_post_detail` | `platform: "youtube"`、`videoId` |
| 视频评论 | `get_social_post_comments` | `platform: "youtube"`、`videoId` |
| 评论回复 | `get_social_comment_replies` | `platform: "youtube"`、该评论的 `reply_continuation_token` 传入 `cursor` |
| 公开视频字幕 | `get_youtube_video_captions` | `videoId`，可选 `languageCode`、`format` |
| 频道长视频列表 | `get_youtube_channel_videos` | `channelId` |
| 频道 Shorts 列表 | `get_youtube_channel_shorts` | `channelId` |

例如，读取指定频道的长视频：

```json
{"command":"get_youtube_channel_videos","request":{"channelId":"<频道真实 ID>"}}
```

从真实的 `watch?v=`、`youtu.be/`、`shorts/` 或 `live/` 链接提取 `videoId`。从 `/channel/UC…` 路径或视频详情返回的 `channel_id` 获得频道 ID。只有 @handle 时，从可核实的同频道公开视频详情解析频道 ID，或请用户给出一条代表视频。保留频道和视频的原始身份关系。

## 返回字段

| 场景 | 读取位置 |
| --- | --- |
| 搜索视频 | `data.videos[]` 和 `data.shorts[]`；`channels[]`、`playlists[]` 单独处理 |
| 频道长视频 | `data.videos[]`，作品 ID 为 `video_id`，原视频链接为 `url` |
| 频道 Shorts | `data.shorts[]`，作品 ID 为 `video_id`，原视频链接为 `video_url`；`view_count_text` 保留实际展示精度 |
| 单条详情 | `data` 内的 `video_id`、`video_url`、`channel_id`、`channel_url`、`title`、`description` 和实际返回的公开指标 |
| 评论及回复 | 两个命令均从 `data.comments[]` 读取，使用 `comment_id`、`content`、`author.display_name`、`published_time` 和实际返回的互动字段 |
| 字幕 | `data.content` 是字幕正文，按 `data.format` 保存，语言核对 `data.language_code` |

## 翻页与验收

- 搜索、频道长视频、Shorts、评论和回复的续页值都读取各自响应的 `data.continuation_token`。搜索续页传 `request.nextToken`，频道长视频、评论和回复传 `request.cursor`，Shorts 传 `request.continuationToken`。同一查询续页时保留原输入，并原样传回该查询最新的 `data.paginationContext`（若返回）。Shorts 返回 `has_more=false` 时结束；其他列表没有可用续页值时结束。
- 评论的首条回复请求使用该条父评论的 `reply_continuation_token`。回复有下一页时再使用回复自身返回的游标。达到目标、成功空页、整页无新增、没有可用游标、续页参数组合重复或业务失败时结束。按视频 ID 和评论 ID 去重，长视频与 Shorts 分开统计。评论列表为空只表示本次没有取到评论。
- 字幕核对语言、真实内容和时间码。若仅返回 `available_languages` 或缺语种说明，则该次没有取得字幕正文。只有用户选择可用语种后才据此查询。
- 交付记录来源、范围与实际返回指标。需要 Excel 时，视频与频道链接保存为可点击超链接。


鉴权失败或入口不可用时，按[配置引导](auth-prompt.md)处理。
