# TikTok 命令

业务入口是小题 collect_overseas，不用 collect_domestic。下面名称是 command 值，request 使用本命令精确字段。TikTok 不等于抖音，不使用抖音工具或鉴权凭据。

## 命令表
| 子命令 | 必要输入 | 可选字段 |
| --- | --- | --- |
| search_tiktok_posts | keyword | offset、sortType、publishTime、region、timeout、paginationContext |
| get_tiktok_post_detail | postId | timeout、paginationContext |
| get_social_post_comments | platform=tiktok、awemeId | cursor、timeout、paginationContext |
| get_social_comment_replies | platform=tiktok、awemeId、commentId | cursor、timeout、paginationContext |
| get_social_user_profile | platform=tiktok，uniqueId／secUid 至少一个 | timeout、paginationContext |
| get_social_user_posts | platform=tiktok、secUid | cursor、sort、timeout、paginationContext |

通用 get_social_post_detail 也支持 platform=tiktok、postId，但常规使用 get_tiktok_post_detail 即可，避免重复查询。不得改成 videoId、id 或 url。

## 视频搜索
```json
{"command":"search_tiktok_posts","request":{"keyword":"singapore travel"}}
```
sortType 枚举为 RELEVANCE、MOST_LIKED。publishTime 枚举为 ALL、ONE_DAY、ONE_WEEK、ONE_MONTH、THREE_MONTHS、HALF_YEAR。大小写必须一致，不传中文排序或抖音枚举。未要求筛选时省略；region 的可选值按当前 Schema 和用户目标确认，不自行限定默认国家。

响应常见 data.data[] 的 aweme_info：aweme_id、desc、author、statistics、video 等。以实际字段为准，过滤非作品卡片；作品 ID 取 aweme_id 字符串，不从浮点型辅助字段恢复。作者 unique_id 与 sec_uid 各自保留，不能混用。

续查将最新 data.cursor 原样传到 offset，保持相同查询与筛选；has_more=false、无游标或无新增作品就停。offset 不是本地数组下标，不按固定数量自增。

## 详情与评论
```json
{"command":"get_tiktok_post_detail","request":{"postId":"真实作品ID"}}
```
详情和评论的标识字段不同：详情用 postId，评论与回复用 awemeId。均来自同一真实作品 ID，但请求键不能统一重命名。

详情按真实原始结构提取文案、作者、发布时间、封面／媒体与 statistics；可能是对象或列表包装，不把平台原始结构硬套成统一 items。不保证播放地址无水印、最高画质或长期可用。

```json
{"command":"get_social_post_comments","request":{"platform":"tiktok","awemeId":"真实作品ID"}}
```
评论常见 data.comments[]、cursor、has_more、total。只按真实 cid／评论 ID、text、digg_count、create_time、user 和回复相关字段整理。回复数不代表已获得全部回复；仅为用户需要的父评论继续查询。

```json
{"command":"get_social_comment_replies","request":{"platform":"tiktok","awemeId":"真实作品ID","commentId":"真实父评论ID"}}
```
回复必须同时有作品 ID 和父评论 ID，不能把用户 ID 当 commentId。评论／回复各自使用本次结果的 cursor，不能互相套用；无续查值或无新增评论就停。当前未提供评论自定义排序参数。

## 账号与作品
uniqueId 是公开用户名（与个人主页 @ 后标识对应），secUid 是实际返回的加密账号标识。已知用户名时先 profile(uniqueId)，将真实 user.sec_uid／secUid 接到主页作品请求。只有 secUid 时可直接查 profile／posts，不先搜索探测连接。不能把昵称或数字 uid 填进 secUid。

```json
{"command":"get_social_user_profile","request":{"platform":"tiktok","uniqueId":"真实用户名"}}
```
profile 常见 data.user，提取真实昵称、简介、头像、认证及 follower_count 等公开计数。粉丝数是数量指标，当前命令不返回可分页的粉丝名单或关注关系，不承诺人群画像。

```json
{"command":"get_social_user_posts","request":{"platform":"tiktok","secUid":"真实secUid"}}
```
主页作品常见 data.aweme_list、max_cursor、min_cursor、has_more。继续向下取作品时使用返回的 max_cursor 到 cursor，并保留相同账号；不把 min_cursor 与 max_cursor 混用。sort 的实际枚举为 LATEST、MOST_POPULAR，大小写保持一致；未要求时省略。不假设置顶作品或接口顺序等于纯时间倒序。

## 链接入口与范围
从用户明确给出的标准 TikTok /@用户名/video/作品ID 链接可按结构提取真实 ID／用户名，保留原链接作为来源。短链没有专用解析命令时不能编造 ID；需要宿主可靠展开或用户提供标准链接，再继续 MCP 查询。不调用抖音／小红书的 fetch_content_detail 处理 TikTok。

本包不提供发布、私信、直播商品、粉丝名单、广告后台、历史增长曲线或自动监控。文案／评论／计数不等于实际看过视频，完整视听拆解需另有可用工具或用户素材。
