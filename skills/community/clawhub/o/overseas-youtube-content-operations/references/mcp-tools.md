# YouTube 采集与媒体工具

## YouTube 公开内容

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
- 字幕核对语言、真实内容和时间码。返回字幕文件或地址时读取检查；无公开字幕时，有用户授权的媒体可按下节做转写。
- 交付记录来源、时间范围、采集时间和实际返回的指标。Excel 的视频与频道链接保存为超链接，HTML 报告引用实际研究来源。

## 媒体能力按需调用

| 目的 | 实际工具及关键参数 | 边界 |
| --- | --- | --- |
| 视频画面与声音理解 | `mcp__ai_tool_center__analyze_video`，顶层 `video_url` | 必须为模型可公开访问的视频资源，不能默认观看页就是媒体直链；大小不超过 50 MB |
| 媒体技术属性 | `mcp__ai_tool_center__analyze_media`，`request.media_type` 和一种实际来源 | 只读尺寸、时长、格式等，不做内容理解 |
| 缩略图生成 | `mcp__ai_tool_center__generate_image`，`request.model`、`request.items[].prompt`；参考图为 `images` | 模型/尺寸按当前枚举，单次最多 9 项；方案不等于图片 |
| 新视频生成 | `mcp__ai_tool_center__generate_video`，`request.model`、`prompt` 及模型要求的时长/比例等 | 使用实际支持参数；新建任务一次，记录 job_id |
| 查询生成视频 | `mcp__ai_tool_center__get_video_generation`，顶层 `job_id` | 只有 succeeded 和真实结果才能交付成片 |
| 从媒体提取字幕 | `mcp__ai_tool_center__submit_media_text_extraction`，`request.object_key`、`mode`，可选 `language` | mode 为 `asr` 或 `burned_subtitle`；object_key 必须来自真实上传 |
| 查询字幕任务 | `mcp__ai_tool_center__get_media_text_extraction`，`request.task_id` | 成功后检查文本、时间码及实际返回字幕文件 |

`analyze_video` 的素材大小未知或超限时，按注册说明先用 `submit_video_target_size_compression` 将 `max_output_size_mb` 设为 47，再经 `get_video_target_size_compression` 取得成功的 download_url；其他必填参数以当前 schema 为准。长视频可按实际需求分段，需记录覆盖范围。

本地媒体先用实际上传工具；`direct_upload_media` 返回真实来源后再引用，`prepare_media_upload` / `prepare_image_upload` 只返回准备参数时，需另行核实受控上传成功，不能把“准备上传”当“已上传”。只传任务需要的素材。

公开视频没有可用字幕时，已有授权可用媒体且确需转写，可使用上述字幕提取流程；不能凭脚本编造真实 SRT 时间码。生成视频按模型单次时长限制处理，超过上限才分段，连续镜头按能力使用前段参考；拼接、裁剪、配音或烧录字幕须另查当前编辑工具，未实际执行时只交付剪辑方案。
