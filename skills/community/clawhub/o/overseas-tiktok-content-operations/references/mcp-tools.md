# TikTok 采集与媒体工具

## TikTok 公开内容

调用 `mcp__ai_tool_center__collect_overseas`，顶层传 `command` 和 `request`。

| 工作 | command | request 首次请求字段 |
| --- | --- | --- |
| 按关键词搜索作品 | `search_tiktok_posts` | `keyword` |
| 单条作品详情 | `get_tiktok_post_detail` | `postId` |
| 创作者资料 | `get_social_user_profile` | `platform: "tiktok"`，按已知标识传 `uniqueId` 或 `secUid` |
| 创作者主页作品 | `get_social_user_posts` | `platform: "tiktok"`、`secUid` |
| 作品评论 | `get_social_post_comments` | `platform: "tiktok"`、`awemeId` |
| 评论回复 | `get_social_comment_replies` | `platform: "tiktok"`、`awemeId`、`commentId` |

例如，关键词搜索：

```json
{"command":"search_tiktok_posts","request":{"keyword":"camping light"}}
```

从真实 TikTok 作品链接的 `/video/<ID>` 或 `/photo/<ID>` 提取 ID，短链接先确认其实际落地地址。详情用 `postId`，评论与回复用 `awemeId`。账号链接里的 @用户名用于创作者资料的 `uniqueId`，查主页作品时从资料或真实结果取 `secUid`。以字符串保留 ID，防止长数字失真。

主题或话题词可以用作关键词。需要限定某个标签时，逐条检查实际返回的标签。筛选按用户指定的范围及可用字段执行。

## 翻页与验收

- 搜索首屏省略 `offset`。当返回 `has_more` 时，搜索按 `offset: 20`、`40` 等以 20 为步长继续，原样传回 `paginationContext`（若返回）。主页作品、评论和回复续页则使用各自返回的 `cursor` 和上下文。每次查询保持原筛选条件。
- 先核对业务状态，再读实际作品。搜索样本可能位于 `data.data[].aweme_info`，跳过无作品的卡片，按作品 ID 去重。评论与回复分别计数，缺失指标留空或标为未返回。
- 达到范围、明确没有下一页、没有有效游标、游标重复或失败时结束。说明采样边界与可用时间范围。
- 交付使用返回的作品链接和主页链接；需要从已验证的作者与作品 ID 组合链接时，先核对归属和可打开性。Excel 保存为超链接。HTML 报告引用相应来源。

## 媒体能力（只在需要时加载）

以下工具均由小题工具中心提供；调用前按实时 Schema 确认必填参数、模型与限制，不硬编码长期有效的模型清单。

| 工作 | 工具 | 关键输入／结果 |
| --- | --- | --- |
| 本地参考图片上传准备 | `mcp__ai_tool_center__prepare_image_upload` | file_paths、system；它生成上传命令，不等于已经上传。仅在受控上传成功后使用对应 image_url |
| 图片内容理解 | `mcp__ai_tool_center__analyze_image` | image_url，公开 HTTP(S) 图片；不是图片生成或文字坐标 OCR |
| 公开视频内容理解 | `mcp__ai_tool_center__analyze_video` | video_url；要求可访问的视频资源，不把普通帖子页面当视频文件 |
| 新图片生成 | `mcp__ai_tool_center__generate_image` | request.model、request.items[].prompt，可选参考 images；同次多图按接口支持范围合并提交 |
| 新视频生成 | `mcp__ai_tool_center__generate_video` | request.model、prompt、时长及所需参考素材；参数按实时模型约束，保存真实 job_id |
| 视频生成结果 | `mcp__ai_tool_center__get_video_generation` | job_id；仅成功状态且有实际 video_url 才算生成成功 |
| 时间线裁剪／拼接 | `mcp__ai_tool_center__submit_media_timeline` | request.assets、output_key 等；使用实际 COS object_key，不伪造素材键 |
| 时间线结果 | `mcp__ai_tool_center__get_media_timeline_result` | request.task_id；只查询已经提交的任务 |
| 技术元数据 | `mcp__ai_tool_center__analyze_media` | 按实时 Schema；结果只能说明分辨率、时长等技术信息，不能代替内容理解 |

analyze_video 当前限制为不超过50 MB的公开视频；大小未知或超限时，先按实时定义使用 submit_video_target_size_compression，max_output_size_mb=47，再用 get_video_target_size_compression 的成功 download_url。压缩默认保留源素材，不擅自启用删除源文件。无法获得合规可访问素材时明确受限，不假称已看过。

本地视频／音频需按实时上传工具返回完成上传，不凭空构造公网地址。生成视频的总时长、分段、连续参考按所选模型定义处理；已提交任务查询进度，不重复创建。轮询遵循工具建议并设置有限轮次，未完成则交付处理中状态与任务标识，不能给虚假的成片链接。
