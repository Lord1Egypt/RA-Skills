# 出参字段

字段以接口出参为准。本技能**不改名、不补字段**。

**数据为接口当次快照，时效性以接口为准**。空字符串和数字 0 可能不出现。交付前会丢掉缺主键的占位项（无 `aweme_id` / 无 `cid`）。

三个命令成功时 `results` 都是**数组**。

## 视频搜索 `tt_search`

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `aweme_id` | string | 作品 ID。交给评论命令（无 omitempty） |
| `desc` | string | 作品描述 |
| `create_time` | number | 发布时间，Unix 秒 |
| `author_id` | string | 作者数字 uid。**不要**交给作品命令 |
| `author_uid` | string | 作者用户名 unique_id（主页 @ 后那段） |
| `author_nickname` | string | 作者昵称 |
| `author_avatar` | string | 作者头像 URL |
| `author_sec_uid` | string | 作者 sec_uid（`MS4w` 开头）。交给作品命令 |
| `author_follower_count` | number | 作者粉丝数 |
| `author_following_count` | number | 作者关注数 |
| `collect_count` | number | 收藏数 |
| `comment_count` | number | 评论数 |
| `digg_count` | number | 点赞数 |
| `download_count` | number | 下载数 |
| `forward_count` | number | 转发数 |
| `play_count` | number | 播放数 |
| `repost_count` | number | 原样返回（用户文档未单独释义） |
| `share_count` | number | 分享数 |
| `whatsapp_share_count` | number | WhatsApp 分享数 |
| `share_url` | string | 分享 URL（采集端常已去 query）。查评论优先用 `aweme_id` |
| `dynamic_cover` | string | 动态封面 URL（**字符串**，不是列表） |
| `play_addr` | string | 播放 URL，可能过期。本技能不下载 |
| `duration` | number | 视频时长原样整数；一般为毫秒 |
| `tags` | string[] | 标签 |
| `suggest_words` | string[] | 评论框推荐词 |

## 博主作品 `tt_post`

`results` 是视频数组。没有单独的博主粉丝对象（粉丝可看搜索里的 `author_follower_count`）。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `aweme_id` | string | 作品 ID。交给评论（无 omitempty） |
| `desc` | string | 描述 |
| `create_time` | number | Unix 秒 |
| `music_title` | string | 音乐标题 |
| `music_author` | string | 音乐作者 |
| `music_duration` | number | 音乐时长原样整数；一般为秒 |
| `music_play_url` | string | 音乐播放 URL |
| `video_url` | string[] | 播放 URL 列表，可能过期 |
| `video_cover` | string | 封面 |
| `video_duration` | number | 视频时长；一般为毫秒 |
| `comment_count` | number | 评论数 |
| `digg_count` | number | 点赞数 |
| `download_count` | number | 下载数 |
| `play_count` | number | 播放数 |
| `share_count` | number | 分享数 |
| `forward_count` | number | 转发数 |
| `whatsapp_share_count` | number | WhatsApp 分享数 |
| `collect_count` | number | 收藏数 |
| `repost_count` | number | 原样返回 |
| `tags` | string[] | 标签 |
| `share_url` | string | 分享 URL |
| `suggest_words` | string[] | 推荐词 |

采集端在无更多作品时可能塞入 `aweme_id` 为空、`desc` 为 `No more videos` 的占位；本技能会丢掉这类项。若过滤后为空 → `empty` / `NO_MATCH`。

## 视频评论 `tt_comment`

没有 IP 归属地字段。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `cid` | string | 评论 ID |
| `text` | string | 原文 |
| `create_time` | number | Unix 秒 |
| `digg_count` | number | 点赞 |
| `reply_comment_total` | number | 回复数 |
| `user_id` | string | 评论者数字 uid。**不要**交给作品 |
| `user_uid` | string | 评论者用户名 |
| `user_nickname` | string | 昵称 |
| `user_sec_uid` | string | sec_uid。可交给作品命令 |

缺 `cid` 的项会被丢掉。

## 空搜索说明

搜索结果为空时，Go `UpdateSearch` 拒绝落库（`errcode: 3`「结果为空」），任务常停在处理中。付费轮询约 24 秒后多为 `PENDING`，**不是** `empty`。作品/评论允许保存空数组，可直接得到 `empty` / `NO_MATCH`。
