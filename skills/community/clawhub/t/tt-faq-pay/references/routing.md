# 自然语言 → 命令 / 参数映射

> **何时读**：口语参数推导拿不准、或要把「爆款/近一周」落到具体 flag 时再读。日常选命令以 `SKILL.md` 识别卡为准。

| 用户口语 | 命令 | 参数推导 |
| --- | --- | --- |
| 爆款、高赞、什么火、点赞最多 | `search-cli.js --sort 1` | 最多点赞 |
| 搜索相关度、默认搜索 | `search-cli.js --sort 0` | 搜索**没有**「按最新发布」 |
| 近一天、今天 | `search-cli.js --time 1` | |
| 近一周、这周 | `search-cli.js --time 7` | `--time 7`，**不是 2** |
| 近一月 / 近三月 / 近半年 | `--time 30` / `90` / `180` | |
| 美国区 / 英国 / 日本 / 韩国（搜索） | `--region US` / `GB` / `JP` / `KR` | 省略则默认按美国区检索。英国用 `GB`（`UK` 会规范成 `GB`） |
| 博主最近发了什么 | `post-cli.js --sort 0 --limit N` | 不传 sort 就是最新 |
| 这个博主什么最火 | `post-cli.js --sort 1` | |
| 评论区、舆情 | `comment-cli.js` | 默认 10；勿超 40 |

## 链接消歧

| 形态 | 只能给 |
| --- | --- |
| `tiktok.com/@用户名`、`@用户名`、整段 `MS4w` sec_uid | `post-cli.js` |
| `…/@用户名/video/数字`、纯数字 `aweme_id` | `comment-cli.js` |
| `vm.tiktok.com` / `vt.tiktok.com` / `/t/` 短链 | **拒绝**，请用户换成标准链接 |
| `/photo/` 图文 | **拒绝** |
| 数字 `author_id` / `user_id` | **不要**交给作品；用 `author_sec_uid` / `user_sec_uid` |

搜索的 `--sort 1` 是最多点赞。作品的 `--sort 1` 是最热，`--sort 0` 才是最新。非法 `--region`（如 `XX`、`EU`）会直接失败。

完整枚举取值见 [options.md](options.md)。缺参话术见 [ask.md](ask.md)。

## English

Map “爆款” → search `--sort 1`, “这周” → `--time 7` (not 2), “日本区” → `--region JP`. Profile / sec_uid → posts; `/video/` or aweme_id → comments. Reject short links and `/photo/`. Caps: 30 / 30 / 40.
