# Instagram 命令

调用小题 collect_overseas。独立搜索命令无需 platform；通用详情／评论／账号命令必须填 platform=instagram。别把 Instagram 和 TikTok 的参数互换。

## 命令表
| 子命令 | 必要输入 | 可选字段 |
| --- | --- | --- |
| search_instagram_general | keyword | paginationToken、timeout、paginationContext |
| search_instagram_hashtag_posts | hashtag | endCursor、timeout、paginationContext |
| search_instagram_reels | keyword | paginationToken、timeout、paginationContext |
| get_social_post_detail | platform=instagram、code | timeout、paginationContext |
| get_social_post_comments | platform=instagram、code | minId、sortOrder、timeout、paginationContext |
| get_social_comment_replies | platform=instagram、mediaId、commentId | minId、timeout、paginationContext |
| get_social_user_profile | platform=instagram、username | timeout、paginationContext |
| get_social_user_posts | platform=instagram、username | paginationToken、timeout、paginationContext |

## 三种搜索
```json
{"command":"search_instagram_general","request":{"keyword":"singapore travel"}}
```
通用关键词结果可能含作品或其他卡片，按真实返回类型提取，不能保证它是独立“搜用户／搜地点”接口。作品集合可位于外层 data 的 data.items，count 是服务返回计数；逐条确认 code、caption、user 与内容类型。

```json
{"command":"search_instagram_hashtag_posts","request":{"hashtag":"singapore"}}
```
hashtag 传话题词本身，如 singapore；不将整个标签 URL 或搜索句子填入。不要按单次结果声称全话题数据。帖子集合常见于 data.data.hashtag.edge_hashtag_to_media.edges[].node，分页在该对象的 page_info（has_next_page、end_cursor）。edge_hashtag_to_top_posts 也可能含作品，按用户目标选择并按作品 ID 去重，不能与普通集合重复计数。

```json
{"command":"search_instagram_reels","request":{"keyword":"singapore travel"}}
```
Reels 用关键词搜索，不是将所有 Instagram 帖子都视作视频；作品类型以真实 media_type／product_type／is_video 等信息为依据。

general／reels 的 pagination_token 映射到 paginationToken；hashtag 的 end_cursor／对应实际续查值映射到 endCursor。返回字段有变化时按实际数据与实时定义处理，不猜 snake_case 请求名，不用 page 自增。

## 详情与身份区分
```json
{"command":"get_social_post_detail","request":{"platform":"instagram","code":"真实作品shortcode"}}
```
code 是作品 shortcode，例如标准 /p/、/reel/ 或 /tv/ URL 中明确的作品段，不是完整 URL，也不是数字 mediaId。仅从用户提供或真实搜索结果取 code，不编造或从昵称推算。

详情按实际 data 包装提取 code、数字 id／pk、caption.text、user、taken_at、like_count、comment_count、play_count／view_count、image_versions、video_versions、carousel_media 等。轮播按真实媒体列表整理，不能把封面当全部图片；隐藏点赞或缺失播放等字段不补 0。数字 mediaId 必须取作品本身的真实 id／pk，不取 caption.id 或 user.id。

## 评论与楼中楼
```json
{"command":"get_social_post_comments","request":{"platform":"instagram","code":"真实shortcode"}}
```
一级评论用 code；回复命令使用数字 mediaId 加父评论 commentId。这两个参数不是 shortcode 的别名。作品详情中的评论数量和空 preview_comments 不是评论正文；edge_media_to_comment.count 也不是父评论 ID。只从实际评论条目获取父评论 ID，不用作品 ID、caption.id 或用户 ID 替代。缺少父评论 ID 时不调用回复入口。接口返回解析错误时停止该分支，保留已取得的详情或作品数据，并说明评论查询未完成；不能将解析失败解释为零评论。

```json
{"command":"get_social_comment_replies","request":{"platform":"instagram","mediaId":"真实作品mediaId","commentId":"真实父评论ID"}}
```
先取真实评论 ID，并在搜索／详情未给数字作品 ID 时补详情。按真实评论文本、作者、时间、点赞、回复计数整理，回复数不是已拿到的回复。评论与回复各自按实际 minId 续查，不能互相传递游标；sortOrder 实际枚举为 newest、popular，未要求时省略。切换有效排序不能作为修复服务端解析失败的办法。没有支持参数时不承诺最新／最热全量排序。

## 账号主页、粉丝数和作品
```json
{"command":"get_social_user_profile","request":{"platform":"instagram","username":"真实用户名"}}
```
username 取公开账号名或标准主页链接中的真实用户名，不是昵称、数字用户 ID 或 @ 后的一段猜测。用户对象常见于 data.data，公开字段含 username、biography、follower_count、following_count、media_count、is_verified 等；结构变化时按实际响应提取，不承诺精确后台统计或粉丝名单。

```json
{"command":"get_social_user_posts","request":{"platform":"instagram","username":"真实用户名"}}
```
主页作品的续查 token 原样放到 paginationToken，保留相同账号；置顶与合集可能影响顺序，不以一页列表推断完整历史。作品内容类型按返回值区分图片、轮播与 Reels，不默认只含图片。

## 边界
当前命令里的“粉丝”是公开粉丝数量等资料字段，不含逐个粉丝／关注者名单。没有 Stories 私密内容、私信发布、广告投放／商店商品、后台人群画像或自动监测。公开数据访问失败不通过用户登录 Cookie、换账号或隐藏接口绕过。
