# 小题海外公开数据

先读取当前会话的小题工具声明。实际调用 `mcp__ai_tool_center__collect_overseas`，传顶层 `command` 与 `request`。部分客户端的前缀不同，按当前工具显示名称识别。表中命令是参数值。

| 平台 | 搜索作品 | 作品详情 |
| --- | --- | --- |
| TikTok | `search_social_posts`，`platform:"tiktok"`、`keyword`，可用 `region:"US"`、`publishTime:"ONE_WEEK"` | `get_social_post_detail`，`platform:"tiktok"`、`postId` |
| YouTube | `search_social_posts`，`platform:"youtube"`、`keyword`，可用 `uploadDate:"thisWeek"` | `get_social_post_detail`，`platform:"youtube"`、`videoId` |
| X | `search_social_posts`，`platform:"twitter"`、`keyword`，可用 `searchType:"LATEST"` | `get_social_post_detail`，`platform:"twitter"`、`tweetId` |
| Reddit | `search_social_posts`，`platform:"reddit"`、`keyword` | `get_social_post_detail`，`platform:"reddit"`、`postId` |

小题已实际返回 Reddit 搜索、详情与评论数据。部分客户端的简述没有列出 Reddit，按当前入口的实际路由能力判断。Reddit 的 `postId` 保留 `t3_` 前缀。已知 `/r/.../comments/<id>/...` 可从实际链接取 ID 并加此前缀。账号和作品 ID 优先使用原始字符串，避免超长整数精度损失。

搜索响应常见路径以实际数据为准。TikTok `data.data[].aweme_info`，YouTube `data.videos[]` 与 `data.shorts[]`，X `data.timeline[]`，Reddit `data.search.dynamic.components.main.edges[].node.children[].post`。详情嵌套层与搜索可不同。`success:true`、`code:200` 后还需核对实际对象和记录，空列表单列。

首次请求不传游标。续页保留同平台、查询词与筛选条件，带回该查询的实际 `paginationContext` 和游标。TikTok 搜索 `cursor → offset`、YouTube 搜索 `continuation_token → nextToken`、X 搜索 `next_cursor → cursor`、Reddit 搜索 `main.pageInfo.endCursor → cursor`。 未返回下一页或游标重复时停止。保留游标原值和类型。

用平台原帖、官方主页或已核实的 permalink 对外引用。可见数字保留口径和采集时间。缺失不补零。鉴权失败转 [配置引导](auth-prompt.md)，单平台错误保留其他平台结果。超时只对有恢复依据的失败项再试一次。

## 七天窗口与热榜

- TikTok 搜索设 `publishTime:"ONE_WEEK"`，需要时传国家 `region`。按作品 `create_time` 和可见地区复核。
- YouTube 搜索设 `uploadDate:"thisWeek"`，观察 `published_time`，临界候选补详情里的 `publish_date` 或 `upload_date`，记录精度。
- X 用 `searchType:"LATEST"` 与查询语句里的 `since:YYYY-MM-DD` 缩小范围。用 `created_at` 重新判断，日期操作符不代替时区计算。
- Reddit 搜索只传 `platform:"reddit"` 与 `keyword`，再读取结果 `post.createdAt` 本地过滤。不要把 TikTok 的 `sortType`、`publishTime` 或其他未验证日期字段用于 Reddit。`after:` 关键词不作为已验证的日期过滤。必要时用同查询续页，遇到结果不足就保留真实数量。
- 热度使用同平台可见指标。TikTok/YouTube 可用播放、赞和评论，X 可用回复、转帖与赞，Reddit 可用 `score` 与 `commentCount`。数值只是采集快照，Reddit 净分不等于点赞。只有多时点可比快照才能描述涨幅或加速。
- 当前小题目录的 `collect_domestic.HotTopic` 是国内入口。未确认有海外热榜时，用宿主浏览器或网页检索核对 [TikTok Creative Center 趋势](https://ads.tiktok.com/creative/creativeCenter/trends) 或 [Google Trends Trending Now](https://trends.google.com/trending) 的实际市场、榜单窗口和当前日期。公开榜单不可访问时省略该来源，保留通过小题取得的近七天样本。
