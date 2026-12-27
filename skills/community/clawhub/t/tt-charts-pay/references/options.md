# 参数与调用说明

> **何时读**：需要确认枚举取值、拼完整命令参数时再读。日常选命令以 `SKILL.md` 为准；口语 → flag 见 [routing.md](routing.md)。

命令在技能目录下执行。stdout 是一份 JSON 信封，字段见 `assets/*.schema.json`。这里只说明输入和该选哪个命令。

没有关键词或链接时先问，不要空跑。`http://` 会改成 `https://`。`tiktok.com` / `m.tiktok.com` 会补成 `www.tiktok.com`。协议和主机名不区分大小写。含空格的关键词要放在一对引号里。

`--url` 支持**整段粘贴含 tiktok.com 的分享文案**：会抽出链接并去掉 query/hash。短链 `vm`/`vt`/`/t/` 与 `/photo/` 本地直接拒绝。

`--json-args` 可与命令行 flag 混用：**以命令行最终解析结果为准**；付费重试请看 stdout 里的 `request`。`--out-trade-no` / `--url` / `--keyword` / `--region` 必须带值，裸 flag 会在付钱前失败。

付费版条数对齐包月套餐：搜索 ≤30，作品 ≤30，评论 ≤40。非法枚举、非法 `region` 或越界数量会在付钱前失败，不会改成默认值。

## 1. 先选命令

| 任务 | 脚本 | 最少输入 | 付费 body `action` |
| --- | --- | --- | --- |
| 按关键词搜公开视频 | `scripts/search-cli.js` | `keyword` | `tt_search` |
| 看一个博主的作品 | `scripts/post-cli.js` | 主页 / `@用户名` / `sec_uid` | `tt_post` |
| 只拉一条视频的评论 | `scripts/comment-cli.js` | `/video/` 或纯数字 `aweme_id` | `tt_comment` |

## 2. 关键词搜索

```bash
node scripts/search-cli.js --keyword "AI" [选项]
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--keyword` | 搜索关键词，必填 | 1–100 个字符。不能是链接，不含 `< > " '`。保留 emoji |
| `--sort` | 排序 | `0` 相关度（默认），`1` 最多点赞。**没有「最新发布」** |
| `--time` | 发布时间 | `0` 全部（默认），`1` 近 1 日，`7` 近 7 日，`30` 近 1 月，`90` 近 3 月，`180` 近 6 月 |
| `--region` | 搜索地区 | ISO 3166-1 正式分配的 alpha-2（如 `US`/`GB`/`CA`/`AU`/`JP`/`KR`/`SG`/`HK`）。省略或空=不传，默认按美国区检索。别名 `UK`→`GB`。非法码（如 `XX`/`EU`）失败 |
| `--limit` | 返回数量 | `1–30`，默认 `10` |
| `--out-trade-no` | 支付单号 | 付完后重试时带上 |
| `--dry-run` | 只校验 | 不下单 |
| `--help` `-h` | 帮助 | 无 |

`--time 2` 会失败（不是两天、也不是一周）。搜索没有 `--duration`。`region` 仅影响搜索；作品与评论命令无此参数。

`results` 是视频数组。互动数是数字。下一步：评论用 `aweme_id`；作品用 `author_sec_uid`。

## 3. 博主作品

```bash
node scripts/post-cli.js --url "https://www.tiktok.com/@username" --limit 20
node scripts/post-cli.js --url "MS4wLjABAAAA..." --sort 1 --limit 20
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 主页、`@用户名` 或整段 `MS4w` sec_uid，必填 | 最长 255 |
| `--sort` | 排序 | `0` 最新（默认），`1` 最热 |
| `--limit` | 作品数量 | `1–30`，默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

不接受视频链接、纯数字 `aweme_id`、短链、`/photo/`。结果是**作品数组**，没有单独的粉丝总数对象（粉丝可看搜索结果里的 `author_follower_count`）。会过滤无 `aweme_id` 的占位（如「No more videos」）。

## 4. 视频评论

```bash
node scripts/comment-cli.js --url "https://www.tiktok.com/@username/video/1234567890123456789" --limit 40
node scripts/comment-cli.js --url 1234567890123456789 --limit 40
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | `/video/数字id` 或纯数字 `aweme_id`，必填 | 最长 255 |
| `--limit` | 评论数量 | `1–40`，默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

不接受主页、sec_uid、短链、`/photo/`。没有 IP 归属地字段。

`results` 是评论数组。要看评论者发过什么，把 `user_sec_uid` 交给作品命令。

## English

Caps: search ≤30, posts ≤30, comments ≤40. Search `--sort 1` = most liked (no newest). Optional `--region` ISO alpha-2 (omit = US-default retrieval; `UK`→`GB`). Post `--sort 0` = newest (default), `1` = hottest. Actions: `tt_search` / `tt_post` / `tt_comment`. No short links / `/photo/`.
