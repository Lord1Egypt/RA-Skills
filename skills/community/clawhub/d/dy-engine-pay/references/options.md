# 命令参数

路径相对于技能根：`node "<SKILL_ROOT>/scripts/<命令>.js"`。命令行统一用短参数：`--sort`、`--time`、`--duration`、`--content`、`--limit`。发给支付接口的正文用长字段名：`sort_type`、`publish_time`、`filter_duration`、`content_type`，由命令写入，调用方不要手改。`--json-args` 里优先写短键（如 `"sort":1`），也接受长键；不要短长混用导致重试时 `BODY_MISMATCH`。含空格或中文时用双引号。

每次查询 0.20 元。第一次不要带 `--out-trade-no`。stdout 为 `payment_required` 时，用户付完后用相同业务参数加上 `--out-trade-no` 再执行一次。成功后该单号不能再用。加 `--dry-run` 只校验参数并打印将发送的 `request`，不会下单。

## 综合搜索 `search-cli.js`

搜视频或图文。找账号用用户搜索；已有主页链接用作品命令。

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--keyword` | 搜索关键词 | 1–50 个字符，不要传链接 | 是 | |
| `--sort` | 排序（正文 `sort_type`） | 0 综合 / 1 最多点赞 / 2 最新发布 | 否 | 0 |
| `--time` | 发布时间（正文 `publish_time`） | 0 全部 / 1 一天内 / 7 七天内 / 180 半年内 | 否 | 0 |
| `--duration` | 时长（正文 `filter_duration`） | 0 不限 / 1 一分钟以下 / 2 一到五分钟 / 3 五分钟以上 | 否 | 0 |
| `--content` | 内容类型（正文 `content_type`） | 0 不限 / 1 视频 / 2 图文 | 否 | 0 |
| `--limit` | 条数 | 1–30 | 否 | 10 |
| `--out-trade-no` | 已支付单号 | 仅支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

```bash
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 教程"
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI" --sort 1
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 模型" --time 7
node "<SKILL_ROOT>/scripts/search-cli.js" --keyword "AI 教程" --sort 2 --time 180 --limit 20
```

超过 30 条会得到 `PLAN_LIMIT`，不要改成 30 后自动再跑。`--sort`、`--time`、`--duration`、`--content` 不在上表取值内，或 `--limit` 不是 1–30 的整数，会在付钱前得到 `INVALID_ARGS`。不要改成合法值后自动再跑。更多数据请用户到 https://www.guaikei.com 用手机号注册并开通 TOKEN。

成功时 `results` 是作品数组。字段含义见 [fields.md](fields.md)。用 `share_url` 或 `url` 接详情、评论；用 `author_sec_uid` 拼主页 `https://www.douyin.com/user/{author_sec_uid}` 接作品列表。

## 用户搜索 `user-search-cli.js`

按关键词找用户、达人、账号。

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--keyword` | 关键词 | 1–50 个字符 | 是 | |
| `--fans` | 粉丝量筛选 | 0 不限；1=1000以下；2=1000-1w；3=1w-10w；4=10w-100w；5=100w以上 | 否 | 0 |
| `--type` | 认证类型筛选 | 0 不限；1 普通用户；2 企业认证；3 个人认证 | 否 | 0 |
| `--limit` | 条数 | 1–20 | 否 | 10 |
| `--out-trade-no` | 已支付单号 | 支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

```bash
node "<SKILL_ROOT>/scripts/user-search-cli.js" --keyword "AI"
node "<SKILL_ROOT>/scripts/user-search-cli.js" --keyword "美妆达人" --limit 20
node "<SKILL_ROOT>/scripts/user-search-cli.js" --keyword "AI" --fans 3 --type 2 --limit 10
```

成功时 `results` 是用户数组。字段含义见 [fields.md](fields.md)。衔接作品列表时用 `https://www.douyin.com/user/{sec_uid}` 作为 `post-cli.js` 的 `--url`。

## 热榜 `hot-cli.js`

按类目取实时热榜。省略 `--category` 为 `default`（热点榜）。显式非法类目支付前失败。

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--category` | 热榜类目 | `default` 热点；`seeding` 种草；`fun` 娱乐；`social` 社会；`challenge` 挑战 | 否 | default |
| `--out-trade-no` | 已支付单号 | 支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

```bash
node "<SKILL_ROOT>/scripts/hot-cli.js"
node "<SKILL_ROOT>/scripts/hot-cli.js" --category fun
node "<SKILL_ROOT>/scripts/hot-cli.js" --category seeding
```

成功时 `results` 是热榜数组。字段含义见 [fields.md](fields.md)。支付正文为 `action=hot` + `category`（后端归一为 `dy_hot`）。

## 博主作品 `post-cli.js`

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | 主页链接或 sec_uid | 见下方 | 是 | |
| `--limit` | 作品条数 | 0–30。0 表示只要博主互动数据，不拉作品列表 | 否 | 10 |
| `--out-trade-no` | 已支付单号 | 支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

主页可以是 `https://www.douyin.com/user/MS4wLjABxxx`、`https://v.douyin.com/xxx`，或直接传 `MS4wLjA` 开头的 sec_uid。整段分享文案也可以，命令会先抽出链接。视频和图文链接会在付钱前被拒绝。搜索结果用 `author_sec_uid`，用户搜索用 `sec_uid`。

```bash
node "<SKILL_ROOT>/scripts/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 20
node "<SKILL_ROOT>/scripts/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 0
```

成功时 `results` 是对象，不是数组：`post` 为作品数组，`user` 为博主信息。字段含义见 [fields.md](fields.md)。`--limit 0` 时 `post` 可能为空，看 `user`。

## 评论 `comment-cli.js`

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | 视频或图文链接，或 aweme_id | 见下方 | 是 | |
| `--limit` | 评论条数 | 1–50 | 否 | 20 |
| `--out-trade-no` | 已支付单号 | 支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

链接可以是 `https://www.douyin.com/video/{aweme_id}`、`https://www.douyin.com/note/{aweme_id}`、`https://www.iesdouyin.com/share/video/{aweme_id}`、`https://www.iesdouyin.com/share/note/{aweme_id}`、`https://v.douyin.com/xxx`，或纯数字 `aweme_id`。整段分享文案也可以，命令会先抽出链接。主页链接会在付钱前被拒绝。详情命令接受同样的链接。

```bash
node "<SKILL_ROOT>/scripts/comment-cli.js" --url "https://www.douyin.com/video/xxx" --limit 40
```

成功时 `results` 是评论数组。字段含义见 [fields.md](fields.md)。本命令最多 50 条。

## 详情 `detail-cli.js`

一条视频或图文的文案、互动、作者和播放地址。不取评论，也不取该作者的作品列表。

| 参数 | 作用 | 可选值 | 必填 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | 视频或图文链接，或 aweme_id | 与评论相同 | 是 | |
| `--out-trade-no` | 已支付单号 | 支付完成后的同一次查询 | 否 | |
| `--help` | 帮助 | | 否 | |

```bash
node "<SKILL_ROOT>/scripts/detail-cli.js" --url "https://www.douyin.com/video/xxx"
```

成功时 `results` 是一条对象，不是数组。字段含义见 [fields.md](fields.md)。图文通常没有 `play_count` 和 `duration`。

## English

Use the short CLI flags above. The paid JSON body uses long names (`sort_type`, `publish_time`, `filter_duration`, `content_type`); the command writes those. Prefer short keys in `--json-args`. Each query is 0.20 CNY. Omit `--out-trade-no` on the first run. After payment, rerun with the same flags plus that trade number. A used trade number cannot be reused.

| Flag | Meaning |
| --- | --- |
| `--keyword` | Search text, 1–50 characters. Do not pass a URL. |
| `--url` | Profile URL, short link, or `sec_uid` starting with `MS4wLjA` for posts. Video, note, short link, or numeric `aweme_id` for detail and comments. A full share paste is accepted; the command extracts the link before payment. The wrong kind of link returns `INVALID_ARGS` and does not order. |
| `--sort` | `0` mixed, `1` most liked, `2` newest. Default `0`. |
| `--time` | `0` any time, `1` last day, `7` last 7 days, `180` last 180 days. Default `0`. |
| `--duration` | `0` any, `1` under 1 minute, `2` 1–5 minutes, `3` over 5 minutes. Default `0`. |
| `--content` | `0` any, `1` video, `2` image post. Default `0`. |
| `--limit` | Search: integer 1–30, default 10. User search: 1–20, default 10. Posts: 0–30, default 10; `0` returns the profile only. Comments: 1–50, default 20. Detail has no limit. |
| `--out-trade-no` | Trade number from the payment envelope. Same query only. |
| `--dry-run` | Validate flags and print `request` only. No payment. |

Values outside those sets, or a non-integer limit, return `INVALID_ARGS` before payment. A limit above the cap returns `PLAN_LIMIT`. Do not rewrite either and run. More data is a TOKEN at https://www.guaikei.com. Image posts often omit `play_count` and `duration`.
