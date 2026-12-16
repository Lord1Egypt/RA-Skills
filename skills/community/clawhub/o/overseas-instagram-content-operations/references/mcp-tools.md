# Instagram 与媒体工具路由

## Instagram 公开内容

Instagram 公开数据统一通过已注册 MCP 工具 `collect_overseas` 调用。每次提供 `command` 和该命令对应的 `request`；不得把内部子命令当作单独 MCP 工具。请求字段大小写必须与下表一致，只传当前子命令支持的字段。

| 任务 | command | Instagram request 必填项 | 可选项 |
| --- | --- | --- | --- |
| 搜索 Instagram 内容 | `search_instagram_general` | `keyword` | `paginationToken`、`timeout`、`paginationContext` |
| 搜索 Reels | `search_instagram_reels` | `keyword` | `paginationToken`、`timeout`、`paginationContext` |
| 搜索话题帖子 | `search_instagram_hashtag_posts` | `hashtag` | `endCursor`、`timeout`、`paginationContext` |
| 按平台搜索帖子 | `search_social_posts` | `platform: "instagram"`、`keyword` | `paginationToken`、`timeout`、`paginationContext` |
| 查看公开账号资料 | `get_social_user_profile` | `platform: "instagram"`、`username` | `timeout`、`paginationContext` |
| 查看账号公开作品 | `get_social_user_posts` | `platform: "instagram"`、`username` | `paginationToken`、`timeout`、`paginationContext` |
| 查看作品详情 | `get_social_post_detail` | `platform: "instagram"`、`code` | `timeout`、`paginationContext` |
| 查看作品评论 | `get_social_post_comments` | `platform: "instagram"`、`code` | `minId`、`sortOrder`、`timeout`、`paginationContext` |
| 查看评论回复 | `get_social_comment_replies` | `platform: "instagram"`、`mediaId`、`commentId` | `minId`、`timeout`、`paginationContext` |

调用示例：

```json
{
  "command": "search_instagram_reels",
  "request": {"keyword": "sustainable skincare"}
}
```

从链接提取作品 `code` 时，只在 Instagram `/p/<code>/` 或 `/reel/<code>/` 这类路径中识别明确编码；短链或无法解析的链接不得猜编码。评论回复所需的 `mediaId`、`commentId` 应取自真实工具响应，不由作品 URL 或用户名推导。

分页只回传该命令响应中的对应游标：账号作品、关键词搜索使用返回的 `paginationToken`；话题帖子使用 `endCursor`；评论使用响应提供的 `minId`。若响应没有游标或明确表示结束，不自行改用其他字段或重复第一页。工具返回多少处理多少，不宣称采全历史作品、全部评论或所有楼中楼。

检查 MCP 响应的 `isError` 以及服务结果中的 `success`、`code`、`msg` 和 `data`。区分鉴权／计费错误、业务失败、空结果和缺字段；不把空结果解释为账号不存在。若单条内容无法访问，保留真实状态并继续处理其余有效结果。

## 媒体理解与生成

媒体按需调用以下当前注册工具；模型与参数限制以调用时 Schema 为准，不在 Skill 中固定模型清单。

| 任务 | 工具 | 必填输入 | 结果处理 |
| --- | --- | --- | --- |
| 理解图片 | `analyze_image` | `image_url` | 仅用于可公开访问的图片内容理解，不等同于文字坐标 OCR |
| 理解视频 | `analyze_video` | `video_url` | 视频须可访问且不超过 50 MB；只分析，不生成或剪辑 |
| 生成图片 | `generate_image` | `request.model`、`request.items`；每项需 `prompt` | 仅在响应给出对应成功项和实际图片地址时标记已生成 |
| 生成视频 | `generate_video` | `request.model`、`request.prompt` | 保存返回的真实 `job_id`，再用 `get_video_generation` 查询；成功并返回成品地址才标记完成 |
| 准备本地参考图 | `prepare_image_upload` | `system`、`file_paths` | 只提供上传参数，须经受控上传并核实结果 |
| 需要可复用媒体对象时上传 | `direct_upload_media` | `request.media_type` 及一种受支持的来源 | 仅在后续步骤确实需要公网地址或 COS 对象键时上传 |

生成视频前按所选模型 Schema 检查时长、分辨率、宽高比和参考素材限制。已提交任务只查询，不重复生成。工具返回任务编号并不代表媒体已生成；未取得成功状态和真实成品地址时不得交付为成品。对于本地参考图片，上传前确认系统路径与所用素材对应。

## 能力边界

本路由用于公开 Instagram 搜索、账号／作品资料、评论与评论回复，以及媒体理解和生成。它不提供 Instagram 发帖、排期、评论回复发送、账号简介修改或 Insights 后台读取。需要复盘后台指标时，分析用户提供的报表；需要发布时交付可复制草稿，不声称已发布。

