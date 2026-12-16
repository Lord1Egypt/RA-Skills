# 小题工具调用：Facebook 采集与媒体

## 入口与能力边界

Facebook 数据统一调用小题 MCP 的 `collect_overseas`，使用顶层 `command` 和 `request`。客户端可能将入口显示为 `mcp__ai_tool_center__collect_overseas`，以当前会话暴露的完整名称为准。下表中的子命令不是独立 MCP 工具。

先看入口的 **inputSchema**，特别是 `request` 的参数说明。总 description 可能仍只列 TikTok / Instagram / X / YouTube；不能仅凭这段旧说明判断 Facebook 不支持，也不能因此改用历史 `social` 网关。实际定义中应存在相应 command 和 facebook 参数分支，缺失时说明当前连接的能力缺口。

| 任务 | `command` | `request` 必填 | 按需使用的字段 |
| --- | --- | --- | --- |
| 搜索公开帖子 | `search_social_posts` | `platform: "facebook"`、`keyword` | `startDate`、`endDate`、`cursor`、`timeout`、`paginationContext` |
| 将主页链接解析为 ID | `get_facebook_user_id` | `url` | `timeout`、`paginationContext`；此命令不传 `platform` |
| 读取主页公开作品 | `get_social_user_posts` | `platform: "facebook"`、`profileId` | `cursor`、`timeout`、`paginationContext` |
| 读取帖子评论 | `get_social_post_comments` | `platform: "facebook"`、`postId` | `cursor`、`timeout`、`paginationContext` |
| 展开某条评论回复 | `get_social_comment_replies` | `platform: "facebook"`、`postId`、`commentId`、`expansionToken` | `timeout`、`paginationContext` |

参数名和大小写不得改写：主页 ID 入参是 `profileId`，不是 `profile_id`；帖子评论入参是 `postId`，不是 `url`。ID 保留为字符串，避免长整数精度损失。可选日期筛选按当前定义核对格式；不明时先不加，返回后依据时间字段筛样，不能编造接口没有的 `region`、排序或数量字段。

当前 Facebook 分支没有独立账号资料、单帖详情、群列表/成员、私信、发帖或排期工具。不要把 `get_social_user_profile` 或 `get_social_post_detail` 的其他平台分支套给 Facebook。公开作品不能替代 Meta 后台 Insights。

## 调用示例

关键词检索：

```json
{"command":"search_social_posts","request":{"platform":"facebook","keyword":"portable coffee maker"}}
```

主页 URL → ID：

```json
{"command":"get_facebook_user_id","request":{"url":"<用户提供或真实检索返回的 Facebook 主页 URL>"}}
```

把上一步返回的 `data.profile_id` 原样填到 `profileId`：

```json
{"command":"get_social_user_posts","request":{"platform":"facebook","profileId":"<data.profile_id>"}}
```

评论查询优先用返回作品的非空 `comments_id` 作为 `postId`；它可能是 pfbid 或 permalink 字符串，必须原样保留。不要因为参数叫 postId 就强行换成数字 `post_id`。

```json
{"command":"get_social_post_comments","request":{"platform":"facebook","postId":"<作品 comments_id 原文>"}}
```

仅在有展开令牌且需要补充回复上下文时展开；单条长时间没有结果时停止该分支，注明回复未取得，用已取得的顶层评论继续交付，不重复提交等待。

展开回复时，`commentId`、`expansionToken` 必须来自同一条实际返回的评论，`postId` 保持与其所属帖子一致。缺展开令牌就不调用，不用 ID、cursor 或链接拼造令牌。作品的数字 `post_id` 用于去重与来源标识，评论用的 `comments_id` 单独保存。实测同一有评论帖子用数字 `post_id` 得到空数组，而原样传其 pfbid 形式的 `comments_id` 能取得评论；有评论数却返回空时先检查这个字段，不能立即判断没有评论。缺少 `comments_id` 时，只能使用已知有效的评论标识，或将评论标为未取得，不试遍多个猜测 ID。

## 返回与字段速查

优先读取工具当次返回的 `structuredContent`；若只有文本内容，解析其中 JSON。以下路径相对业务 JSON，不能多套一层工具包装。成功须同时检查 MCP `isError`、业务 `success` 和 `code`；`code: 200` 且 `success: true` 的空结果表示本次未取得样本，不等于鉴权失败或全站没有相关内容。

| 路径 | 含义与处理 |
| --- | --- |
| `data.profile_id` | URL 解析得到的主页标识；不是完整主页资料 |
| `data.results[]` | 搜索、作品列表、评论列表的结果数组；先识别当前任务再解析 |
| `data.cursor` | 下一批游标，可为很长的序列化字符串；原样回传，不能自行拆解生成 |
| `data.paginationContext` | 当前采集的上下文；翻页时与对应结果的 cursor 一起原样传回，不混用其他查询的上下文 |
| `data.request_id` | 请求追踪号，供排错；不是 postId 或生成任务编号 |
| `data.results[].post_id`、`.url` | 作品标识与原帖链接，去重和来源使用 |
| `.comments_id` | 评论接口使用的帖子标识，和数字 `post_id` 区分保存 |
| `.author.id`、`.author.name`、`.author.url` | 作品作者的公开标识、名称与主页；不代表粉丝数或受众所在地 |
| `.message`、`.timestamp`、`.type` | 正文、Unix 秒时间戳与内容类型；转换时间时写明时区 |
| `.reactions_count`、`.reactions` | 反应总数及分类，反应总数不等于点赞数 |
| `.comments_count`、`.reshare_count` | 评论数、分享数；字段缺失或 null 不作 0 |
| `.video_view_count` | 公开视频观看数，可能为 null；不能据此补算观看互动率 |
| `.image.uri`、`.album_preview[].image_file_uri` | 单图、相册媒体地址，可能为空 |
| `.video`、`.video_files`、`.video_thumbnail` | 视频信息、可用媒体文件与缩略图；先检查实际类型/内容，不把帖子页 URL 当视频文件 |

上表点号缩写均续接 `data.results[]` 中的作品对象。评论列表的字段如下：

| 评论字段 | 用法 |
| --- | --- |
| `comment_id` | 评论标识，原样填 `commentId`，不自行 Base64 解码后替换 |
| `message`、`created_time` | 评论原文及 Unix 秒时间；图片/贴纸评论可能没有可用正文 |
| `reactions_count`、`replies_count` | 反应与回复数，前者可能为数字字符串；明确可解析才转数值 |
| `expansion_token` | 同条评论的回复展开令牌，原样填 `expansionToken` |
| `legacy_comment_id`、`reply_id`、`parent_comment_id` | 保留用于追踪上下文，不与 `comment_id` 或 `expansion_token` 随意互换 |

评论总数字段或 `top_comments` 不能替代实际取得的评论范围。回复只按同条评论的真实令牌查询；有回复数但没有可用令牌时说明未展开。

翻页只为补足用户需要的样本或时间范围：取得足量相关样本、游标为空、游标重复、连续一页没有新增作品，或达到事先声明的采集上限即停。搜索空时，可去掉可选筛选或换一个同义关键词复核一次；仍为空就说明范围，不轮番猜参数。

出错先区分：明确 401／认证失效按配置引导恢复；403 先核对实际权限错误，不一律要求重新授权；参数错误核对 schema；单条资源不可读或空数组是数据缺口，改用已有样本或请用户补材料，不把所有业务失败都说成没连接。

## 素材理解与生成

仅在任务需要时调用，按当前工具定义选择模型和合法规格。

| 任务 | 工具短名 | 参数 |
| --- | --- | --- |
| 理解图片 | `analyze_image` | 顶层 `image_url` |
| 理解视频 | `analyze_video` / `analyze_video_with_prompt` | 顶层 `video_url`；后者另传 `prompt`，可要求开头、镜头时间线、演示证据与结尾动作 |
| 生成图片 | `generate_image` | `request.model`、`request.items[].prompt`，按需 `items[].images`、`request.size` |
| 生成视频 | `generate_video` | `request.model`、`request.prompt`，按模型要求传 `duration`、`ratio`、`resolution` 和参考素材 |
| 查询视频 | `get_video_generation` | 顶层 `job_id`，只使用提交返回的编号 |

- **生成提示词以画幅开头**，如「竖版 9:16，15 秒……」「方形 1:1……」。继续写主体、场景、构图、品牌元素与文字；视频补各段画面、动作、镜头、口播语言和音效。提示词画幅与接口比例一致，模型、分辨率和时长遵守当次 schema；不把单一模型规格当通用值。
- 本地图片用 `prepare_image_upload`，顶层 `system`、`file_paths`；本地音视频用 `prepare_media_upload` 的 `request.system`、`request.file_paths`，通过受控接口上传成功后使用对应资源。`direct_upload_media` 使用 `request.media_type` 和实际支持的来源字段，客户端与远端不能共享本地路径时改走上传。
- 视频理解要求真实媒体 URL，大小不超过 50MB；大小未知或超限时，用 `submit_video_target_size_compression` 压至 47MiB，再用 `get_video_target_size_compression` 成功返回的 `download_url`。CDN 直链模型抓取失败时，先用同一作品已返回的备用直链；仍失败则下载后经 `prepare_media_upload` 上传，用实际返回的公开媒体 URL 重试。无法处理时仅交付已取得的文字结构，说明未完成画面分析。
- 视频生成只提交一次；轮询沿用 job_id。成功后验证资源可打开、画面与脚本相符。没有实际成功产物时交付脚本或提示词，不称已生成视频。
