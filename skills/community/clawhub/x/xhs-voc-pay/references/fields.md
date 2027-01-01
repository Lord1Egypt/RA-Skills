# 出参字段

`results` 与用户端接口的业务数据一致，本技能不改名、不补字段。**数据为接口当次快照，时效性以接口为准**；隔一段时间再查，点赞、收藏、评论等可能变化。空字符串和数字 0 可能不出现。

笔记链接用 `https://www.xiaohongshu.com/explore/{id}`，有 `xsec_token` 时加上 query。主页用 `https://www.xiaohongshu.com/user/profile/{user_id}`。

互动数字段常为**字符串**，比较前先转成数字。

## 笔记搜索

`results` 是笔记数组。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `id` | string | 笔记 ID。可交给详情、评论 |
| `xsec_token` | string | 拼详情链接时常用 |
| `type` | string | 笔记类型 |
| `title` | string | 标题 |
| `desc` | string | 描述 |
| `publish_time` | string | 发布时间 |
| `timestamp` | string | 时间戳 |
| `user.user_id` | string | 作者 ID |
| `user.nickname` | string | 作者昵称 |
| `user.red_id` | string | 小红书号一类字段 |
| `liked_count` | string | 点赞数 |
| `collected_count` | string | 收藏数 |
| `comment_count` | string | 评论数 |
| `shared_count` | string | 分享数 |
| `image_list` | string[] | 图片 URL |
| `video_url` | string | 视频 URL |
| `video_duration` | string | 视频时长 |

## 博主作品

`results` 是对象 `{ "note": [], "user": {} }`，不是数组。`limit` 为 0 时 `note` 可能为空，博主数据在 `user`，这时仍是成功。`error` 非空时，命令以 `status=error`、`error_code=FAILED` 返回，`message` 就是这句。

`user`：

| 字段 | 含义 |
| --- | --- |
| `nickname` / `desc` | 昵称、简介 |
| `user_id` / `red_id` | 用户 ID、小红书号 |
| `share_link` | 分享链接 |
| `fans` / `follows` | 粉丝、关注 |
| `interaction` | 获赞与收藏合计一类字段 |
| `liked` / `collected` | 获赞、收藏 |
| `ipLocation` | IP 属地（驼峰） |
| `note_num_stat` | 笔记数量统计对象 |

`note[]`：

| 字段 | 含义 |
| --- | --- |
| `id` / `xsec_token` | 笔记 ID 与 token |
| `type` / `title` / `desc` | 类型、标题、描述 |
| `create_time` | 创建时间 |
| `liked_count` / `likes` / `comments` / `nice` / `collected` / `share` / `view` | 互动相关 |
| `cover` / `images` / `video` / `video_url` / `video_duration` | 媒体 |

比较点赞、评论、收藏时优先用 `liked_count`、`comments`、`collected`。

## 笔记详情

`results` 是一条对象，不含评论。

| 字段 | 含义 |
| --- | --- |
| `title` / `content` | 标题、正文 |
| `publish_time` / `ip_location` | 时间、属地 |
| `liked_count` / `collected_count` / `comment_count` / `shared_count` / `nice_count` | 互动 |
| `image_list` | 图片 URL 列表 |
| `video_url` | 视频 URL 字符串数组 |
| `note_statement` | 笔记声明 |
| `tags` / `topics` | 标签名、话题名字符串数组 |
| `user.user_id` / `user.nickname` / `user.red_id` | 作者 |

## 笔记评论

`results` 是评论数组。

| 字段 | 含义 |
| --- | --- |
| `id` / `content` / `create_time` | 评论 ID、正文、时间 |
| `ip_location` / `like_count` | 属地、点赞 |
| `user.user_id` / `user.nickname` / `user.red_id` | 评论者 |
| `sub_comments` | 一层回复，字段与评论相同 |

## English

Field names match the API. Counts are often strings. Posts return `{ note, user }`. Detail has no comments. Build explore links from `id` + optional `xsec_token`.
