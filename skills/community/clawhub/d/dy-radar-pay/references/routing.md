# 口语到命令

选命令以 `SKILL.md` 为准。这里只解决「最火、近一周、看粉丝」该落成哪个参数。

| 用户口语 | 命令 | 参数 |
| --- | --- | --- |
| 搜一下 AI 相关的视频 | `search-cli.js --keyword "AI"` | 视频或图文 |
| 找做 AI 的对标账号 / 搜达人 | `user-search-cli.js --keyword "AI"` | 用户，不是视频 |
| 今天抖音热搜 / 热点榜 | `hot-cli.js` | 默认 `default` |
| 娱乐热榜 / 种草榜 | `hot-cli.js --category fun` / `--category seeding` | 类目见 options |
| 点赞最多 / 最火 | `search-cli.js --keyword "AI" --sort 1` | sort=1 |
| 最新的，要 20 条 | `--keyword "AI 教程" --sort 2 --limit 20` | sort=2 |
| 近一周最火 | `--keyword "短视频" --time 7 --sort 1` | 一周 = 7 |
| 半年内最火 | `--keyword "AI 教程" --sort 1 --time 180` | 半年 = 180 |
| 只要 1 分钟以下 | `--keyword "减肥" --duration 1` | |
| 只要图文，前 30 条 | `--keyword "AI 模型" --content 2 --limit 30` | 30 已是上限 |
| 这个博主最近发了什么 | `post-cli.js --url <主页> --limit 20` | 没说条数时默认 10，可以先问 |
| 他多少粉丝 | `post-cli.js --url <主页> --limit 0` | 只要互动数据 |
| 评论区在说什么 | `comment-cli.js --url <视频链接> --limit 40` | 最多 50 |
| 评论里的痛点 | `comment-cli.js --url <视频链接> --limit 50` | 50 是上限，不够就说明只能看这 50 条 |
| 按关键词找评论里的线索 | 先 `search-cli.js`，再用结果里的视频链接跑 `comment-cli.js` | 不要编造手机号或微信号 |
| 又要线索又要痛点 | 先追问 | 二选一 |
| 这条多少播放 / 看文案 | `detail-cli.js --url <视频链接>` | 不加 limit |
| 搜索结果第 3 条展开 | `detail-cli.js --url <该条的 url 或 share_url>` | |
| 用户结果里这个账号看作品 | `post-cli.js --url https://www.douyin.com/user/<sec_uid>` | |

枚举见 [options.md](options.md)。缺参见 [ask.md](ask.md)。

## English

Ask the user in their language. These rows only map English phrasing to flags. Command choice still follows `SKILL.md`.

| User says | Command | Flags |
| --- | --- | --- |
| Search AI videos | `search-cli.js --keyword "AI"` | Video or image posts |
| Find AI creators / accounts | `user-search-cli.js --keyword "AI"` | People, not videos |
| Today's Douyin hot chart | `hot-cli.js` | default `default` |
| Entertainment / seeding chart | `hot-cli.js --category fun` / `--category seeding` | See options |
| Most liked / hottest | `search-cli.js --keyword "AI" --sort 1` | sort=1 |
| Latest 20 | `--keyword "AI tutorial" --sort 2 --limit 20` | sort=2 |
| Hottest from the last 7 days | `--keyword "short video" --time 7 --sort 1` | 7 days = 7 |
| Hottest from the last 6 months | `--keyword "AI tutorial" --sort 1 --time 180` | 180 days = 180 |
| Under 1 minute | `--keyword "fitness" --duration 1` | |
| Image posts only, 30 items | `--keyword "AI model" --content 2 --limit 30` | 30 is the cap |
| What this creator posted lately | `post-cli.js --url <profile> --limit 20` | Default limit is 10 |
| How many followers | `post-cli.js --url <profile> --limit 0` | Profile counts only |
| What the comments say | `comment-cli.js --url <video> --limit 40` | Cap is 50 |
| Views or the caption | `detail-cli.js --url <video>` | No limit |
| Open result number 3 | `detail-cli.js --url <that item's url or share_url>` | |
| Open this account's posts | `post-cli.js --url https://www.douyin.com/user/<sec_uid>` | |

Enums are in [options.md](options.md). If the keyword or link is missing, ask before running. Do not invent phone numbers or WeChat ids.
