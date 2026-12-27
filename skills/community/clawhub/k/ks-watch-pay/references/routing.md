# 自然语言 → 命令 / 参数映射

> **何时读**：口语参数推导拿不准、或要把「爆款/近一周」落到具体 flag 时再读。日常选命令以 `SKILL.md` 识别卡为准。

| 用户口语 | 命令 | 参数推导 |
| --- | --- | --- |
| 爆款、高赞、什么火 | `search-cli.js --sort 2` | 最多点赞 → sort=2（不是最新） |
| 最新、刚发的 | `search-cli.js --sort 1` | |
| 近一天、今天 | `search-cli.js --time 1` | |
| 近一周、这周 | `search-cli.js --time 7` | `--time 7`，不是 2 |
| 近一月 | `search-cli.js --time 30` | |
| 1 分钟以内 | `--duration 1` | |
| 多少粉丝、获赞 | `post-cli.js --limit 0` | 只要互动数据时**必须显式** `--limit 0`；默认已是 10 条作品 |
| 博主最近发了什么 | `post-cli.js --sort 0 --limit N` | 作品里 sort 0 才是最新 |
| 这个博主什么最火 | `post-cli.js --sort 1` | 默认就是最热 |
| 评论区、舆情 | `comment-cli.js` | 默认 10；归纳观点可加大，勿超 60 |

## 链接消歧

| 形态 | 只能给 |
| --- | --- |
| `…/profile/{id}`、纯数字 `user_id` | `post-cli.js` |
| `…/short-video/{id}`、`v.kuaishou.com/*` | `comment-cli.js` |
| 裸 `3x…` | 未说明用途 → **先问**；已明确要评论 → `comment-cli.js` |
| `user.id` / `kwaiId`（快手号） | **不要**交给作品命令；改用 `user.user_id` 或 `user.url` |

搜索的 `--sort 1` 是最新。作品的 `--sort 1` 是最热，`--sort 0` 才是最新。不传作品 `--sort` 时默认最热。

完整枚举取值见 [options.md](options.md)。缺参话术见 [ask.md](ask.md)。

## English

Map “爆款” → search `--sort 2`, “这周” → `--time 7` (not 2), profile → posts, short-video → comments. Ambiguous bare `3x`: ask first. Multi-step goals are multiple CNY 0.20 payments.
