# 出参字段

`results` 与用户端接口的业务数据一致，本技能不改名、不补字段。**数据为接口当次快照，时效性以接口为准**；隔一段时间再查，点赞、播放、评论等可能变化。空字符串和数字 0 可能不出现：缺 `digg_count` 多半是 0，不要说成「没有这个数据」。

没有 `author_url`、`user_url`、`create_time_str`。主页用 `https://www.douyin.com/user/{sec_uid}`。时间用 `create_time`（unix 秒）自己换算，不要把它当成毫秒。

点赞是 `digg_count`，播放是 `play_count`。图文经常没有 `play_count` 和时长。

## 综合搜索

`results` 是作品数组。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `aweme_id` | string | 作品 ID。可交给详情、评论 |
| `desc` | string | 作品描述 |
| `caption` | string | 作品标题。没有就用 `desc` |
| `create_time` | number | 发布时间，unix 秒 |
| `url` | string | 作品页 URL |
| `share_url` | string | 分享 URL |
| `duration` | number | 视频时长。文档未写单位；数量很大时按毫秒理解，不要把 15000 说成 15000 秒 |
| `dynamic_cover` | string[] | 动态封面 URL 列表 |
| `images` | string[] | 图文的图片 URL |
| `play_addr` | string | 视频播放 / 下载地址 |
| `play_uri` | string | 视频 URI，不一定能当网页打开 |
| `comment_count` | number | 评论数 |
| `digg_count` | number | 点赞数 |
| `share_count` | number | 分享数 |
| `collect_count` | number | 收藏数 |
| `play_count` | number | 播放数 |
| `forward_count` | number | 转发数 |
| `recommend_count` | number | 推荐数 |
| `author_uid` | string | 作者 ID |
| `author_nickname` | string | 作者昵称 |
| `author_avatar` | string | 作者头像 URL |
| `author_sec_uid` | string | 作者 sec_uid。拼主页后交给作品命令 |
| `author_signature` | string | 作者签名 |
| `music_id` | string | 音乐 ID |
| `music_title` | string | 音乐标题 |
| `music_author` | string | 音乐作者 |
| `music_play_url` | string | 音乐播放 URL |
| `tags` | string[] | 标签 |
| `suggest_words` | string[] | 小蓝词 |
| `cha_list` | object[] | 话题。元素为 `id`、`name`、`desc` |
| `mix_id` | string | 合集 ID |
| `mix_name` | string | 合集名称 |
| `comment_list` | object[] | 外露的几条评论，不是完整评论。元素为 `cid`、`text`、`create_time`、`digg_count`、`nickname`。要评论列表用评论命令 |

## 用户搜索

`results` 是用户数组。空字符串和数字 0 可能不出现。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `sec_uid` | string | 用户 sec_uid。拼主页后交给作品命令 |
| `uid` | string | 用户 UID |
| `unique_id` | string | 抖音号 |
| `nickname` | string | 昵称 |
| `avatar` | string | 头像 URL |
| `fans` | number | 粉丝数 |
| `like` | number | 获赞数 |
| `publish_cnt` | number | 作品数 |
| `gender` | number | 性别（上游数值） |
| `verification_type` | number | 认证类型（上游数值） |
| `enterprise_verify_reason` | string | 企业 / 商家认证文案 |
| `custom_verify` | string | 个人认证文案 |
| `live_status` | number | 直播状态，1 表示开播中 |
| `room_id` | string | 直播间 ID |

## 热榜

`results` 是数组。空字符串可能不出现。没有 `author_url` 等补字段。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `word` | string | 热搜词 / 话题词 |
| `position` | string | 当前排名 |
| `hot_value` | string | 热度值 |
| `label` | string | 角标文案 |
| `view_count` | string | 浏览量 |
| `event_time` | string | 上榜 / 事件时间 |
| `word_cover` | string | 话题封面图 URL |
| `video_count` | string | 相关视频数 |
| `discuss_video_count` | string | 讨论视频数 |
| `max_rank` | string | 历史最高排名 |

## 博主作品

`results` 是对象 `{ "post": [], "user": {} }`，不是数组。`limit` 为 0 时 `post` 可能为空，博主数据在 `user`，这时仍是成功。`error` 非空时，命令以 `status=error`、`error_code=FAILED` 返回，`message` 就是这句。先转述 `message`，不要把空列表说成「没发过作品」。这笔查询已经完成，不要用同一单号再查。

`post[]`：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `aweme_id` | string | 作品 ID |
| `desc` | string | 作品描述 |
| `caption` | string | 作品标题 |
| `create_time` | number | 发布时间，unix 秒 |
| `share_url` | string | 分享 URL |
| `video_url` | string[] | 视频 URL 列表 |
| `video_cover` | string | 封面 URL |
| `video_duration` | number | 视频时长。单位约定与搜索的 `duration` 相同 |
| `comment_count` | number | 评论数 |
| `digg_count` | number | 点赞数 |
| `share_count` | number | 分享数 |
| `collect_count` | number | 收藏数 |
| `recommend_count` | number | 推荐数 |
| `music_title` | string | 音乐标题 |
| `music_author` | string | 音乐作者 |
| `music_duration` | number | 音乐时长 |
| `music_play_url` | string | 音乐播放 URL |
| `tags` | string[] | 标签 |
| `suggest_words` | string[] | 小蓝词 |

`user`：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `nickname` | string | 昵称 |
| `sec_uid` | string | sec_uid |
| `signature` | string | 签名 |
| `uid` | string | 博主 ID |
| `unique_id` | string | 抖音号一类的唯一 ID |
| `avatar` | string | 头像 URL |
| `ip_location` | string | IP 位置 |
| `aweme_count` | number | 作品数 |
| `follower_count` | number | 粉丝数 |
| `following_count` | number | 关注数 |
| `total_favorited` | number | 获赞数 |
| `favoriting_count` | number | 用户端文档未定义。不要说成粉丝或获赞 |
| `max_follower_count` | number | 用户端文档未定义。不要说成粉丝数 |

## 详情

`results` 是一条对象，不是数组，不含评论列表。`dynamic_cover` 在这里是字符串，和搜索里的数组不同。图文通常没有 `play_count`、`duration`。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `aweme_id` | string | 作品 ID |
| `desc` | string | 作品描述 |
| `caption` | string | 作品标题 |
| `duration` | number | 时长，毫秒 |
| `ip_attribution` | string | 发布位置 |
| `url` | string | 作品分享 URL |
| `dynamic_cover` | string | 封面 URL |
| `play_addr` | string | 视频播放 URL |
| `play_uri` | string | 视频 URI |
| `comment_count` | number | 评论数 |
| `digg_count` | number | 点赞数 |
| `share_count` | number | 分享数 |
| `collect_count` | number | 收藏数 |
| `play_count` | number | 播放数 |
| `forward_count` | number | 转发数 |
| `recommend_count` | number | 推荐数 |
| `author_id` | string | 作者 UID |
| `author_uid` | string | 作者抖音号 |
| `author_nickname` | string | 作者昵称 |
| `author_avatar` | string | 作者头像 URL |
| `author_sec_uid` | string | 作者 sec_uid |
| `author_signature` | string | 作者简介 |
| `music_id` | string | 音乐 ID |
| `music_title` | string | 音乐标题 |
| `music_author` | string | 音乐作者 |
| `tags` | string[] | 标签 |
| `suggest_words` | string[] | 小蓝词 |
| `cha_list` | object[] | 话题。元素为 `id`、`name`、`desc` |

## 评论

`results` 是评论数组。`reply_comment` 里的元素字段与本表相同，通常只有一条外露回复，不是全部回复。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `cid` | string | 评论 ID |
| `text` | string | 评论内容 |
| `create_time` | number | 评论时间，unix 秒 |
| `ip_label` | string | 评论者 IP 省份 |
| `digg_count` | number | 点赞数 |
| `reply_comment_total` | number | 回复数 |
| `user_uid` | string | 评论者 UID |
| `user_nickname` | string | 评论者昵称 |
| `user_sec_uid` | string | 评论者 sec_uid。要看该用户作品时再拼主页 |
| `reply_comment` | object[] | 外露回复，结构与本表相同 |
