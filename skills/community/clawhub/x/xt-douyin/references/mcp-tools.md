# 小题 MCP 抖音命令

## 调用约定

使用当前宿主实际暴露的小题 `collect_domestic` 工具，如 `ai_tool_center.collect_domestic` 或宿主加前缀后的同名工具。下面列出的名称是 `command` 值，不是十个独立 MCP 工具。调用形状为：

```json
{"command":"search_dy_videos","request":{"keyword":"厦门旅游","page":1}}
```

仅传对应命令明确支持的字段；查询词、作品 ID、主页 ID 和分页上下文来自用户或真实响应。首次查询省略未要求的可选筛选。读取 MCP 本次响应，不猜测同名本地 JSON 文件。

## 1. 搜索视频：search_dy_videos

必填：`keyword`（字符串）。可选字段及已核对枚举：

| 字段 | 值／含义 |
| --- | --- |
| `sortType` | `综合`、`最多点赞`、`点赞最多`、`最新` |
| `publishTime` | `不限`、`最近24小时`、`24小时内`、`最近7天`、`一周内`、`最近6个月`、`半年内` |
| `duration` | `不限`、`1分钟以内`、`1分钟以下`、`1-5分钟`、`1到5分钟`、`5分钟以上`、`超过5分钟` |
| `page` | 整数页码，首查用 `1`，获准继续时递增 |
| `searchId` | 续查沿用当前搜索响应返回的 `search_id`；首查省略 |

不支持 `count`、`pageSize`、`cursor`、`city` 或任意自造筛选。时间／时长等别名选择一个，不同时发送多个。

已观测响应：`data.business_data[]` 为搜索卡片，作品位于卡片的 `data.aweme_info`；只提取实际存在的作品，过滤广告、提示卡等非作品卡片。作品 ID 用字符串 `aweme_id`，不要用可能丢失精度的 `comment_gid`。标题／文案常见 `desc`，互动指标常见 `statistics`，作者 `author`，图文图片 `images`。实时结构不同时以实际结果为准。

分页信息常见于 `data.business_config.has_more` 与 `next_page.search_id`。第二页传 `page=2` 和上页真实 `search_id` 到 `searchId`；不能把响应 `cursor` 改装成不支持的请求字段。返回 `has_more=0`、无新增作品或相同分页上下文时停止。

## 2. 搜索图文：search_dy_images

必填：`keyword`。允许的可选字段仅 `searchId`。返回的是抖音图文作品搜索，不是通用以图搜图。常见作品卡 `data.business_data[].data.aweme_info`，可提取文案、作者、`images` 和互动指标。

当前入口没有 `page`、`cursor`、`count` 等分页参数。只携带 `searchId` 不足以证明已进入下一页；默认仅取本次结果，不承诺全量图文。若用户要更多，先核对当时工具定义是否新增分页支持；没有则明确限制，不循环重复请求。

## 3. 搜索博主：search_dy_users

必填：`keyword`。可选：`page`（整数，首查 `1`）、`userType`。

`userType` 可选：空字符串 `""`、`不限`、`普通用户`、`企业用户`、`认证用户`。省略即可使用服务默认；不传数字类型或星图达人分类。

搜索卡片结构不固定。本次观测 `data.business_data[].data.raw_data` 为 JSON 字符串，其中含 `user_info`；先解析字符串，再取实际存在的 `sec_uid`、`uid`、昵称和公开指标。不要把 JSON 字符串当对象，也不要把卡片数量等同有效博主数。UID、抖音号与 `sec_uid` 不能互换。

## 4. 作品详情：get_dy_video_detail

必填且唯一字段：`videoId`（真实作品 ID，字符串）。不要改为 `awemeId`、`aweme_id`、`id` 或 `url`。

```json
{"command":"get_dy_video_detail","request":{"videoId":"用户提供或真实返回的作品ID"}}
```

已观测主要数据在 `data.aweme_detail`，包括 `aweme_id`、`desc`、`create_time`、`author`、`statistics`、`video`，图文作品是否含图片看真实响应。`statistics` 常见 `digg_count`、`comment_count`、`collect_count`、`share_count`、`play_count`。公开播放量可能返回 `0`，不得据此宣称作品零播放或计算播放互动率。

媒体地址只交付实际返回且与目标对应的值；不保证无水印、最高画质、永久可用或能够下载。技术元数据、文案与评论不足以证明视频镜头、口播内容；视听拆解须另有实际可用的视频理解／转写工具或用户提供的素材。

## 5. 分享链接／短链解析：fetch_content_detail

必填：`link`（保留必要访问参数的真实链接）、`plant="dy"`。`douyin` 不是本命令合法的 `plant` 值。

```json
{"command":"fetch_content_detail","request":{"link":"用户提供的抖音作品或分享链接","plant":"dy"}}
```

Schema 还允许 `token`、`include_comments`、`max_comment_pages`、`cookies`、`auto_cookie`、`use_proxy`；本技能常规调用仅使用 `link`、`plant`。不索要或传入抖音登录凭据，不设置自动获取登录凭据或代理选项。小题 Key 只用于连接认证，绝不填到这里。

已观测规范化字段：`data.post_id`、`title`、`desc`、`nickname`、`sec_user_id`、`user_url`、`create_time`、`liked_count`、`collected_count`、`comment_count`、`share_count`、`video_url`、`video_cover`、`video_duration`、`images`。本次实测 `include_comments=true,max_comment_pages=1` 仍未返回评论列表，因此抖音评论始终按第 6 节另查，不套用其他平台的“详情附带评论”链路。若真实响应另有评论，仅使用实际返回部分。

## 6. 评论：get_dy_video_comments

必填：`videoId`（字符串）。可选：`page`（整数，首查 `1`）、`timeout`。不支持 `sort`、`cursor`、`commentId` 或独立回复分页。

```json
{"command":"get_dy_video_comments","request":{"videoId":"真实作品ID","page":1}}
```

已观测：`data.comments[]`、`has_more`、`cursor`、`total`。评论常见 `cid`、`text`、`digg_count`、`create_time`、`user`、`reply_comment_total`、`reply_comment`。只有实际返回的回复可分析；回复总数不代表已获取全部回复。默认排序由服务决定，不能承诺最新／最热全量排序。

继续采集时递增 `page`，不要把返回 `cursor` 作为请求参数。本次第 1、2 页的返回 cursor 分别为 20、40；这只是响应上下文示例，不将固定步长写成通用换算公式。按 `cid` 去重；达到要求、`has_more=0` 或连续页无新增则停。

## 7. 用户资料：get_dy_user_profile

必填且唯一字段：`secUid`（来自真实结果的 `sec_uid`／`sec_user_id`，或用户明确提供）。不能传数字 UID、抖音号或主页 URL。

已观测主要数据在 `data.user`。只提取真实返回的昵称、简介、头像、认证、粉丝数、关注数、作品数、累计获赞等任务必需字段。公开资料指标不是星图报价、粉丝明细或后台画像。

## 8. 主页摘要：parse_dy_user_summary

必填且唯一字段：`url`（真实完整主页链接）。

已观测返回 `data.sec_user_id`、`user_id`、`douyin_id`、`nickname`、`desc`、`follower_count`、`following_count`、`liked_count`、`work_count`、`user_url`、`source_url`。将真实 `sec_user_id` 传给资料命令的 `secUid` 或作品命令的 `sec_user_id`；不使用 `user_id` 冒充它。

只有用户给作品短链时先调用内容解析，不直接当主页链接解析。主页短链是否可解析以当次真实结果为准；失败时请用户提供完整主页链接，不虚构“任意标识互转”。

## 9. 主页作品：get_douyin_user_posts

使用 `sec_user_id` 或 `profile_url` 至少一个真实身份输入；已有 `sec_user_id` 时优先用它。可选：`max_cursor`、`count`、`session_id`、`allow_degraded`。首查省略游标和会话，`count` 取所需小批数量（本次验证值 `3`），不凭空设定最大值。

```json
{"command":"get_douyin_user_posts","request":{"sec_user_id":"真实sec_user_id","count":3}}
```

返回 `data.items[]` 与 `has_more`、`next_cursor`、`session_id`、`partial`、`collection_complete`、`used_fallback`、`unavailable_fields`、`restarted` 等状态。作品字段常见 `post_id`、`post_url`、`description`、`published_at`、`content_type`、`like_count`、`collect_count`、`comment_count`、`share_count`、`duration`、`video_urls`、`image_urls`。

续查将最新 `next_cursor` 原样映射到 `max_cursor`、最新 `session_id` 原样带回，并保持相同账号。两者类型以真实返回为准，不把 session 当小题 Key。实测续页可以更换 session_id；每次只采用最新返回，不能一直沿用第一页会话。

已观测前两次返回的 `next_cursor` 可以相同而作品不同。不能只看一个 cursor 就判断分页成功或结束；记录账号、cursor、session 与新增 post_id，出现相同分页上下文或无新增作品即停，不靠反复换会话取全量。保留置顶／返回顺序信息，不承诺纯时间倒序。`partial=true`、`used_fallback=true`、缺字段或重启时注明实际状态，不用降级结果声称完整。

## 10. 热点：HotTopic

没有必填字段。可选 `plants`（列表）、`force_refresh`（布尔）。平台枚举：`bd`、`bilibili`、`dy`、`wb`。抖音热点使用：

```json
{"command":"HotTopic","request":{"plants":["dy"]}}
```

不能写 `plants="dy"` 或 `["douyin"]`。常见热点在 `data.dy[]`，字段含 `title`、`hot_count`、`hot_sort`、`gather_time`、`url`。保留 `_sources`、`_errors`、`partial`、缓存／降级信息；URL 为 null 就写“未返回”，不编造作品链接。

这里只是当次抖音热点列表，不包含分类榜、同城榜、低粉爆款榜、直播榜、历史趋势或抖音指数专用查询。需要相关作品时，以实际热点标题调用视频／图文搜索。

## 字段与时间

ID 全程按字符串保存。多个命令字段名刻意不同，不统一重命名请求键。详情／解析／主页作品里的视频时长本次均观测为毫秒（如 6800）；确认当前字段单位后再除以 1000 展示秒，不能默认所有接口相同。Unix 时间戳确认秒／毫秒后转换，按用户指定或已确认时区输出（未知时使用 UTC） 并保留来源查询时间；服务返回日期文本时不擅自猜时区。
