# 出参字段

`results` 与用户端接口的业务数据一致，本技能不改名、不补字段。**数据为接口当次快照，时效性以接口为准**；隔一段时间再查，热度、互动、评论等可能变化。空字符串和数字 0 可能不出现。

## 热搜

`results` 是热搜数组。

| 字段 | 含义 |
| --- | --- |
| `rank` | 排名 |
| `title` | 热搜标题 |
| `hot` | 热度 |
| `label` / `query` / `flag` | 标签、检索词、标记（有则摘） |

向用户摘排名、标题、热度。

## 关键词搜索

`results` 是数组。类型随 `--search-type` 变化。

常见微博条目字段：

| 字段 | 含义 |
| --- | --- |
| `text` | 正文 |
| `url` | 微博链接（可交给评论命令） |
| `created_at` | 发布时间 |
| `reposts_count` / `comments_count` / `attitudes_count` | 转发 / 评论 / 点赞（常为字符串） |
| `user` | 作者信息 |
| `video` | 有视频时出现 |

用户搜索看 `user`（如 `name`、`followers_count`、`description`）。话题看 `topic`，超话看 `chaohua`。

## 博主微博

`results` 是对象 `{ "post": [], "user": {} }`，不是数组。`limit` 为 0 时 `post` 可能为空，博主数据在 `user`，这时仍是成功。

`user`（资料模式常见字段）：

| 字段 | 含义 |
| --- | --- |
| `name` | 昵称 |
| `followers_count` / `friends_count` / `statuses_count` | 粉丝 / 关注 / 微博数 |
| `description` / `verified_reason` | 简介 / 认证 |
| `url` / `location` / `gender` | 主页、属地、性别等 |

`post[]`（列表模式）：

| 字段 | 含义 |
| --- | --- |
| `text` / `url` / `created_at` | 正文、链接、时间 |
| `reposts_count` / `comments_count` / `attitudes_count` | 转发 / 评论 / 点赞（常为字符串） |
| `pics` / `video` / `retweeted` | 图片、视频、转发原博（有则摘） |
| `user` | 列表内嵌作者（字段较少；完整资料用 `--limit 0`） |

## 评论

`results` 是评论数组。

| 字段 | 含义 |
| --- | --- |
| `text` | 评论文本 |
| `created_at` | 时间 |
| `like_counts` | 点赞（常为字符串） |
| `user.screen_name` | 评论者昵称 |
| `comments` | 楼中楼（有则摘） |

不要把评论者当成可私信名单；没有公开联系方式就不要编造。
