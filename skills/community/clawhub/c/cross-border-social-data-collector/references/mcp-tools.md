# 当前 MCP 工具契约

海外社媒任务通过小题 `ai-tool-center` 的 `collect_overseas` 工具调用。根据任务选择对应命令，并按命令要求填写参数。执行时以当前运行环境提供的工具定义为准。

仅在用户本轮明确要求采集且当前会话已找到工具时调用。工具不可见或调用时发现工具未注册，按 SKILL.md「连接与鉴权」处理：完整发送配置引导并结束本轮。

## 调用入口

调用 `collect_overseas` 时，选择对应的 `command`，并在 `request` 中提供该操作所需参数。

```json
{
  "command": "search_social_posts",
  "request": {
    "platform": "instagram",
    "keyword": "camping light"
  }
}
```

`command` 必须是下表枚举中的名称。`request` 字段按所选命令的 Schema 使用，不自行添加同义字段或未声明参数。`platform` 使用小写 `tiktok`、`instagram`、`twitter`、`youtube`、`reddit`。

## 关键词／话题搜索

| 命令 | 必填字段 | 可用字段（除必填外均可选） | 说明 |
| --- | --- | --- | --- |
| `search_social_posts` | `platform`；各平台还需 `keyword` | TikTok: `offset`, `sortType`, `publishTime`, `region`, `timeout`, `paginationContext`; Instagram: `paginationToken`, `timeout`, `paginationContext`; Twitter: `searchType`, `cursor`, `timeout`, `paginationContext`; YouTube: `nextToken`, `uploadDate`, `duration`, `sortBy`, `timeout`, `paginationContext`; Reddit: `paginationContext`, `timeout` | 多平台统一关键词搜索入口 |
| `search_tiktok_posts` | `keyword` | `offset`, `sortType`, `publishTime`, `region`, `timeout`, `paginationContext` | TikTok 专用关键词搜索 |
| `search_instagram_general` | `keyword` | `paginationToken`, `timeout`, `paginationContext` | Instagram 综合搜索 |
| `search_instagram_hashtag_posts` | `hashtag` | `endCursor`, `timeout`, `paginationContext` | Instagram 标签帖子搜索；标签值可按实时 Schema 输入 |
| `search_instagram_reels` | `keyword` | `paginationToken`, `timeout`, `paginationContext` | Instagram Reels 搜索 |

上表是当前 Schema 声明的字段名，不代表已验证所有筛选值或每页数量。TikTok 的 `offset` 等字段只能按当前 Schema 和用户明确条件传入。翻页时只传本次响应真实返回的对应游标或 `paginationContext`，不自行生成页码、游标或过滤字段。

## 已知作品详情、评论和回复

| 命令 | 必填字段 | 按平台可用字段 |
| --- | --- | --- |
| `get_social_post_detail` | `platform` 及平台标识 | TikTok: `postId`; Instagram: `code`; Twitter: `tweetId`; YouTube: `videoId`; Reddit: `postId`（**必须 `t3_` 开头**）；可选 `timeout`, `paginationContext` |
| `get_tiktok_post_detail` | `postId` | 可选 `timeout`, `paginationContext`；只用于 TikTok 单条作品 |
| `get_social_post_comments` | `platform` 及平台标识 | TikTok: `awemeId`; Instagram: `code`; Twitter: `tweetId`; YouTube: `videoId`; Reddit: `postId`（**必须 `t3_` 开头**）；可选平台对应的 `cursor`／`minId`、`sortOrder`／`sortBy`、`languageCode`、`countryCode`、`timeout`、`paginationContext` |
| `get_social_comment_replies` | `platform`；部分平台另需评论标识 | TikTok: `awemeId`, `commentId`; Instagram: `mediaId`, `commentId`; YouTube: `cursor`; 可选 `cursor`, `minId`, `timeout`, `paginationContext`（按对应平台 Schema） |

不要把评论数量当成已返回评论数。当前没有 Twitter 评论回复子命令；不要把帖子评论路由称为回复采集。评论与回复是否可取得，以本次响应为准。

## Reddit 专项说明（实测契约）

- **搜索**：`search_social_posts` + `platform: "reddit"` + `keyword`。返回 Reddit 网页版搜索结构，帖子带 `permalink`（如 `/r/camping/comments/1rtzo3o/...`）、`score`、`commentCount`、社区名等字段；翻页用响应返回的 `paginationContext`。
- **详情**：`get_social_post_detail` 的 `postId` **必须 `t3_` 开头**（如 `t3_1rtzo3o`），直接传裸 ID 会报错。搜索结果的 permalink 里那段 ID 前面加 `t3_` 即可。返回含正文（markdown）、`score`、`commentCount`、`upvoteRatio`、图片 gallery、版（subreddit）信息和发布时间。
- **评论**：`get_social_post_comments` 同样要求 `t3_` 前缀。返回嵌套 `commentForest`：**回复直接内嵌在各评论节点里**（`parentId` 标明父级），不需要单独调回复子命令；深层评论用节点里的 `more.cursor` 翻页。
- **账号能力**：`get_social_user_posts` / `get_social_user_profile` 的 `platform` 枚举**不含 reddit**，Reddit 没有账号作品列表和资料查询能力，不要尝试传 `platform: "reddit"`。

## 账号内容和 YouTube 字幕／频道作品

| 命令 | 必填字段 | 允许字段与范围 |
| --- | --- | --- |
| `get_social_user_posts` | `platform` 及标识 | TikTok: `secUid`; Instagram: `username`; Twitter: `restId`; 可选对应的 `cursor`、`sort` 或 `paginationToken`、`timeout`、`paginationContext`。该命令不含 YouTube。 |
| `get_social_user_profile` | `platform` 及账号标识 | Instagram: `username`; Twitter: `restId`; TikTok 仅在所需账号标识明确时调用。该命令不含 YouTube。 |
| `get_youtube_channel_videos` | `channelId` | 可选 `cursor`, `timeout`, `paginationContext` |
| `get_youtube_channel_shorts` | `channelId` | 可选 `continuationToken`, `timeout`, `paginationContext` |
| `get_youtube_video_captions` | `videoId` | 可选 `languageCode`, `format`, `timeout`, `paginationContext` |

账号工具使用接口要求的内部 ID／用户名。不要把频道名、昵称、handle 或主页 URL 自动改写成 `secUid`、`restId` 或 `channelId`。当前清单没有 YouTube 频道资料查询命令；仅能按实际可用的频道作品、Shorts 和字幕命令工作。

## 使用边界

- 账号相关任务需要对应平台要求的账号标识。用户只提供昵称或主页链接，而工具无法据此识别账号时，补问必要标识，不自行转换或猜测。
- 按当前工具返回继续处理；如果没有可用的后续操作，说明目前能完成的范围。
- 工具定义提供输入参数，不保证某字段必然出现在每条返回记录。每次检查实际响应结构，只提取实际返回的公开字段；缺失留空，不按平台习惯补齐。

## 返回处理

优先查看 MCP 返回的 `structuredContent`；若宿主只返回文本，按实际响应解析。检查返回内容后再映射字段，不预设固定的响应结构。保留平台原始指标名称和含义，排除鉴权信息、内部账号字段及无关临时媒体链接。
