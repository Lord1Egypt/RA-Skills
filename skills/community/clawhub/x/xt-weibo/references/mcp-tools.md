# 微博命令

通过小题 `collect_domestic` 调用，子命令放在 command，精确参数放在 request；优先使用一次查询已返回的文案、媒体与指标，不机械补查。

| 子命令 | 必要输入 | 允许的其他字段 | 主要输出 |
| --- | --- | --- | --- |
| search_weibo_posts | query | page、search_type、start_time、end_time、session_id、allow_degraded | data.items，微博搜索结果 |
| get_weibo_user_posts | uid 或 profile_url 至少一个 | since_id、session_id、allow_degraded | data.items，公开主页微博 |
| get_weibo_post_stats | status_id | allow_degraded | data.metrics，互动指标 |
| get_weibo_post_comments | status_id | max_id、sort_type、session_id、allow_degraded | data.items，评论与分页状态 |
| HotTopic | 无 | plants、force_refresh | 指定 plants=["wb"] 得 data.wb 热点 |

## 搜索

```json
{"command":"search_weibo_posts","request":{"query":"厦门旅游","page":1}}
```

关键词参数是 query，不是 keyword。page 用整数，首查 1。search_type 只接受整数；本包没有可靠的数字语义映射，默认省略，不把任意值标成热门／实时／视频。start_time／end_time 只有在实时定义明确格式、时区与服务含义后使用；未明确时不猜日期格式，先取当前样本再按实际发布时间整理并说明范围。

规范化微博常见 `post_id`、`post_url`、`description`、`title`、`nickname`、`user_id`、`profile_url`、`published_at`、`image_urls`、`video_urls`、`like_count`、`comment_count`、`share_count` 等。微博正文优先真实 description，title 为 null 不编标题。post_url／profile_url 可以缺失，此时列真实 ID 并说明链接未返回，不称为已获得完整来源链接。

搜索可能 `partial=true`，单条字段也可能不可用；不能把 code=200 等同完整搜索。该入口不是独立用户搜索、话题详情或完整品牌舆情数据库；账号筛选只能基于实际返回作者资料。

## 账号与互动

```json
{"command":"get_weibo_user_posts","request":{"uid":"真实微博用户UID"}}
```

uid 只用真实用户标识，profile_url 只用用户提供或返回的完整主页链接；不将昵称、status_id 或短链接尾段当作 UID。当前没有独立用户资料命令，作品里的作者信息不等于完整用户画像、粉丝数变化或认证资料查询。

```json
{"command":"get_weibo_post_stats","request":{"status_id":"真实微博ID"}}
```

status_id 来自真实 post_id 或用户明确提供的微博标识，不改成 id、mid、bid 或 url。微博链接里可能是另一种短标识，不能自行按错误进制转换。没有专用“任意分享短链→正文”或独立微博详情命令；用户只给无法直接识别的链接时，获取明确 status_id 或用用户提供的账号／关键词搜索定位，不调用不支持微博的 fetch_content_detail。

metrics 只解释实际返回的点赞、评论、转发等字段；收藏数、阅读／播放量、曝光与商业效果未返回就不计算，不从点赞反推曝光或涨粉。微博正文与媒体信息优先来自搜索／主页结果，stats 不是详情正文。

## 评论

```json
{"command":"get_weibo_post_comments","request":{"status_id":"真实微博ID"}}
```

sort_type 类型为字符串，只允许 `"0"`、`"1"`。尚无可靠语义对应时默认省略，不将数字猜成最新／最热。max_id 必须为字符串；没有续查值就不传 null。

评论常见 `comment_id`、`text`、`like_count`、`nickname`、`user_id`、`published_at`、`reply_count`、`unavailable_fields`。reply_count 不能当成已取回的回复，当前没有独立楼中楼或转发明细采集命令。

同一命令可能对部分微博返回 success=false、code=400、“采集结果无法完整解析”，另一些微博正常返回。按真实目标分别报告，失败不是“没有评论”，不要对同一目标循环随机试参数。成功返回但 partial=true 也要注明；next_cursor 为空时不能继续翻页。

## 微博热点

```json
{"command":"HotTopic","request":{"plants":["wb"]}}
```

plants 必须为列表；平台枚举为 bd、bilibili、dy、wb，微博写 wb 而不是 weibo。force_refresh 为可选布尔，常规不主动强刷。

热点通常在 data.wb[]，保留真实 title、hot_count、hot_sort、gather_time、url 和 `_sources`、`_errors`、`_fallback_reasons`、`_unavailable_fields`、partial、缓存状态。热点链接未返回时说明，不编造 status_id。热点榜不是话题实时传播曲线、粉丝画像、完整话题 Feed 或历史热搜数据库；按需用真实标题再 query 搜索作品。

## 分页

| 命令 | 如何继续 |
| --- | --- |
| search_weibo_posts | 用最新 next_cursor 所表示的整数页码作为 page，并携带最新 session_id；不存在有效页码就停止 |
| get_weibo_user_posts | 最新 next_cursor 原样映射到 since_id，回传最新 session_id |
| get_weibo_post_comments | 有 has_more 且有字符串 next_cursor 时映射到 max_id，回传最新 session_id |
| get_weibo_post_stats／HotTopic | 当前无请求侧分页，不发明游标字段 |

保持相同关键词／UID／微博和筛选；首查省略会话／游标。按 post_id 或 comment_id 去重，达到用户数量、无更多、无新增或上下文重复时停止。allow_degraded 不默认启用，启用后保留实际降级与缺字段状态。

## 边界

不提供私信、发博、转发／点赞操作、粉丝关注名单、独立用户搜索／资料、完整话题 Feed、商业投放、舆情全量监控或后台管理。评论需求与情绪只是样本判断，不能称为精准客户识别或真实用户身份核验。
