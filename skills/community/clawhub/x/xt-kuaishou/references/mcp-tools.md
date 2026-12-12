# 快手命令

统一调用小题 `collect_domestic`，命令填 `command`，参数填 `request`。复用当前连接；命令名称不是独立 HTTP 路径。

| 子命令 | 必要输入 | 允许的其他字段 | 输出 |
| --- | --- | --- | --- |
| search_kuaishou_videos | keyword | pcursor、session_id、allow_degraded | data.items，搜索作品与分页状态 |
| get_kuaishou_video_detail | photoId | 本包仅使用该必填字段；其他以实时定义为准 | 原始 data.photos 等详情结构 |
| get_kuaishou_video_stats | photo_id | allow_degraded | data.metrics 与缺字段／部分状态 |
| get_kuaishou_video_comments | photo_id | pcursor、session_id、allow_degraded | data.items，一级评论及续查上下文 |
| get_kuaishou_user_posts | user_id 或 profile_url 至少一个 | pcursor、sort、session_id、allow_degraded | data.items，公开主页作品 |
| get_kuaishou_hot_list | board_type | allow_degraded | data.items，榜单条目及部分状态 |

## 精确标识与字段

详情命令的键为驼峰 `photoId`，指标／评论的键为 `photo_id`；这是实际接口差异，不能统一改成 videoId、id 或 url。输入 ID 只来自用户或已成功返回结果。规范化 post_id 可能是数字字符串，post_url 的 short-video 后也可能是不同的短标识；保留二者原值，不自行互转。

主页作品支持真实 user_id 或 profile_url。已有完整主页链接时优先传 profile_url，不用昵称猜用户 ID。搜索卡片可返回数字 user_id 和另一个形式的 profile_url；账号标识与作品标识不能混用。

## 搜索与详情

```json
{"command":"search_kuaishou_videos","request":{"keyword":"厦门旅游"}}
```

搜索规范化字段常见 `post_id`、`post_url`、`title`、`description`、`nickname`、`user_id`、`profile_url`、`published_at`、`cover_url`、`video_urls`、`image_urls`、`duration`、`like_count`、`comment_count`、`collect_count`、`share_count`、`play_count`。只提取实际返回且可用的字段，不将统一结构中的空指标当成真值。

当前搜索入口没有 page、count、时间或排序字段。需要更多时只按 pcursor 续查；按时间范围筛选只能针对实际返回样本在本地整理，不能称为全站时间筛选结果。

```json
{"command":"get_kuaishou_video_detail","request":{"photoId":"真实作品ID"}}
```

详情返回可为原始结构，常见 `data.photos[]`，含 `photo_id`、`caption`、`user_id`、`user_name`、`timestamp`／`time`、`duration`、`like_count`、`comment_count`、`collect_count`、`share_count`、`view_count`、`main_mv_urls`、`cover_thumbnail_urls`、`share_info`。以真实响应为准，不硬套规范化 items，也不保证每个作品均有全部字段。

只有任务缺少文案／媒体／指标时才补详情或 stats，不为每个搜索样本机械调用两者。媒体地址是返回的访问地址，不承诺无水印、最高码率或长期可用。没有实际观看／转写时，只分析文案、封面与评论，不臆造口播和镜头。

## 主页作品

```json
{"command":"get_kuaishou_user_posts","request":{"profile_url":"用户提供或搜索返回的完整主页链接","sort":"latest"}}
```

sort 的实际枚举为 `latest`、`hot`，未指定时可省略。热门样本不代表全站榜单；置顶、接口顺序或部分返回不等于完整时间序列。没有独立用户搜索／资料命令，不把作品中的作者信息包装成完整账号资料、粉丝画像或精确增长趋势。

## 评论

```json
{"command":"get_kuaishou_video_comments","request":{"photo_id":"真实作品ID"}}
```

规范化评论常见 `comment_id`、`text`、`like_count`、`nickname`、`user_id`、`published_at`、`reply_count`、`unavailable_fields`。只分析返回内容；reply_count 不是已获取回复列表。当前没有独立二级回复、弹幕或自定义评论排序命令。

## 热榜

board_type 必填，类型为字符串，实际枚举是 `"1"`、`"2"`、`"3"`、`"4"`、`"5"`、`"6"`。本包验证过 `"1"` 可返回榜单；其余编号未有可靠名称映射，不自行标成同城榜、娱乐榜、体育榜等。用户未指定分类时可用 1 并注明编号，不承诺特定垂直榜。

```json
{"command":"get_kuaishou_hot_list","request":{"board_type":"1"}}
```

条目常见 `title`、`heat`、`rank`、`url`、`unavailable_fields`；允许响应 partial=true，明确这是可用部分。榜单条目不一定是作品，链接缺失不能编作品 ID。按需取真实标题再 search_kuaishou_videos；HotTopic 的平台枚举不含快手，不能用 HotTopic 查询快手榜。

## 分页与状态

search、user_posts、video_comments 续查均将最新 `next_cursor` 原样放到 `pcursor`，并回传最新 session_id；保持相同关键词／账号／作品与排序。游标可以含 `#` 或科学记数法形式的文本，绝不能转浮点或自增。

首查省略游标和会话。has_more=false、无有效 next_cursor、无新增 ID、完整上下文重复或达到用户范围即停。热榜当前没有请求侧分页字段，不因返回 has_more 就编造 pcursor 继续。

统一检查 `partial`、`unavailable_fields`、`used_fallback`、`collection_complete` 与单条 unavailable_fields。allow_degraded 可选但不默认启用；启用时如实说明降级，不能以成功 code 宣称完整。

## 边界

本包不提供直播／商品／订单、粉丝关注名单、私信、独立账号搜索与完整资料、喜欢／收藏列表、创作者后台、投放和付费交易数据。没有对应工具时说明限制，不从抖音参数搬用到快手。持续监测与文件／外部表格导出需宿主另有能力。
