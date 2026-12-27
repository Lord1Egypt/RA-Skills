# 出参字段

`results` 与用户端接口的业务数据一致，本技能不改名、不补字段。**数据为接口当次快照，时效性以接口为准**；隔一段时间再查，点赞、播放、评论等可能变化。空字符串和数字 0 可能不出现。

视频链接用 `https://www.kuaishou.com/short-video/{id}` 或结果里的 `url`。主页用 `https://www.kuaishou.com/profile/{id}` 或 `user.url`。

**类型差异（重要）**：搜索和评论里的互动数常为**数字**；作品列表里的互动数常为**字符串**。比较前先转成数字。

## 视频搜索

`results` 是视频数组。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `id` | string | 视频 ID。交给评论命令 |
| `caption` | string | 视频标题 |
| `timestamp` | number | 发布时间戳 |
| `time` | string | 发布时间 |
| `thumbnail` | string | 封面 URL |
| `mv` | string[] | 视频 URL 列表 |
| `duration` | number | 视频时长 |
| `url` | string | 视频页 URL。交给评论 |
| `user.id` | string | 作者快手号。**不要**交给作品命令 |
| `user.user_id` | number | 作者 UID。交给作品时写成十进制字符串 |
| `user.url` | string | 作者主页。交给作品 |
| `user.name` | string | 作者昵称 |
| `user.avatar` | string | 头像 |
| `like_count` | number | 点赞 |
| `view_count` | number | 播放 |
| `comment_count` | number | 评论 |
| `share_count` / `forward_count` / `collect_count` | number | 分享 / 转发 / 收藏 |

## 博主作品

`results` 是对象 `{ "post": [], "user": {} }`，不是数组。`limit` 为 0 时 `post` 可能为空，博主数据在 `user`，这时仍是成功。`error` 非空时，命令以 `status=error`、`error_code=FAILED` 返回，`message` 就是这句。

`user`：

| 字段 | 含义 |
| --- | --- |
| `user_name` / `user_text` | 昵称、简介 |
| `user_id` | 数字 UID（交给作品命令） |
| `kwaiId` | 快手号。不是 `user_id` |
| `headurl` | 头像 |
| `fan` / `like` / `follow` | 粉丝、获赞、关注（数字） |
| `ipLocation` / `cityName` / `hometown` | 属地相关 |

`post[]`：

| 字段 | 含义 |
| --- | --- |
| `id` / `url` / `caption` | 视频 ID、链接、标题 |
| `like_count` / `view_count` / `comment_count` 等 | 互动（**字符串**） |
| `cover_thumbnail` / `main_mv` / `duration` | 封面、视频、时长 |
| `time` / `timestamp` | 时间（timestamp 此处常为字符串） |

## 视频评论

`results` 是评论数组。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `comment_id` | number | 评论 ID |
| `content` | string | 原文 |
| `liked_count` | number | 点赞 |
| `sub_comment_count` | number | 回复数 |
| `author_name` / `author_id` | string / number | 评论者 |
| `author_area` | string | 属地 |
| `created_at` / `timestamp` | string / number | 时间 |
