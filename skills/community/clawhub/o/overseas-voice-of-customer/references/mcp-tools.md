# 小题海外公开数据

先读取当前会话的小题工具声明。实际调用 `mcp__ai_tool_center__collect_overseas`，传顶层 `command` 与 `request`。部分客户端的前缀不同，按当前工具显示名称识别。表中命令是参数值。

| 平台 | 搜索作品 | 作品详情 | 评论 |
| --- | --- | --- | --- |
| TikTok | `search_social_posts`，`platform:"tiktok"`、`keyword`，可用 `region:"US"`，90 天窗口按实际日期复核 | `get_social_post_detail`，`platform:"tiktok"`、`postId` | `get_social_post_comments`，`platform:"tiktok"`、`awemeId` |
| Instagram | `search_instagram_reels` 或 `search_instagram_general`，均传 `keyword` | `get_social_post_detail`，`platform:"instagram"`、`code` | `get_social_post_comments`，`platform:"instagram"`、`code` |
| YouTube | `search_social_posts`，`platform:"youtube"`、`keyword` | `get_social_post_detail`，`platform:"youtube"`、`videoId` | `get_social_post_comments`，`platform:"youtube"`、`videoId` |
| Reddit | `search_social_posts`，`platform:"reddit"`、`keyword` | `get_social_post_detail`，`platform:"reddit"`、`postId` | `get_social_post_comments`，`platform:"reddit"`、`postId` |

Reddit 三个路由已由小题成功返回真实数据。部分客户端的简述没有列出 Reddit，按当前入口的实际路由能力判断。Reddit 的 `postId` 保留 `t3_` 前缀。已知 `/r/.../comments/<id>/...` 可从实际链接取 ID 并加此前缀。账号和作品 ID 优先使用原始字符串，避免超长整数精度损失。

搜索响应常见路径以实际数据为准。TikTok `data.data[].aweme_info`，Instagram `data.data.items[]`，YouTube `data.videos[]` 与 `data.shorts[]`，Reddit `data.search.dynamic.components.main.edges[].node.children[].post`。详情或评论嵌套层与搜索可不同。`success:true`、`code:200` 后还需核对实际对象和记录，空列表单列。

首次请求不传游标。续页保留同平台、查询词与筛选条件，带回该查询的实际 `paginationContext` 和游标。TikTok 搜索 `cursor → offset`、评论 `cursor → cursor`；YouTube 搜索 `continuation_token → nextToken`、评论 `continuation_token → cursor`；Reddit 搜索 `main.pageInfo.endCursor → cursor`；Instagram 搜索 `pagination_token → paginationToken`，评论仅在实有下一页时沿用 `minId`。 未返回下一页或游标重复时停止。保留游标原值和类型。

用平台原帖、官方主页或已核实的 permalink 对外引用。可见数字保留口径和采集时间。缺失不补零。鉴权失败转 [配置引导](auth-prompt.md)，单平台错误保留其他平台结果。超时只对有恢复依据的失败项再试一次。

## 评论与上下文

Reddit 搜索样本的 `post.id`、`post.permalink`、`post.createdAt` 用于下一步。详情取 `postsInfoByIds`，评论取 `data.postInfoById.commentForest.trees[]`，本次确认评论 ID 为 `node.id`，正文为 `node.content.markdown`，链接为 `node.permalink`，可见净分为 `node.score`，作者去重用 `node.authorInfo.id`（存在时）。父级标识和层级可取树条目的 `parentId`、`depth`。相对链接须补 Reddit 域名后验证。只计实际返回的有效评论，不把 `commentCount` 当作已采集条数。评论 ID 去重，已删除、机器人、纯标签或纯表情单列或剔除。

TikTok 评论读取 `data.comments[]`；YouTube 评论从 `data.comments[]` 取 `comment_id`、`content`、点赞及回复计数。需要 YouTube 字幕时先确定语言轨，调用 `get_youtube_video_captions`，传 `videoId`、`languageCode`、`format:"srt"`，从 `data.content` 取文字。字幕仅用于理解视频上下文。评论相对日期保持精度，日期不明时明确标记。

Instagram 按实际 `code` 尝试评论。返回「解析失败」时检查标识、评论是否关闭或素材是否公开；详情可能给 `preview_comments`，仅非空且可确认是用户评论时可用。没有有效返回时列缺口，不把贴文配文、评论总数或推断写作原话。
