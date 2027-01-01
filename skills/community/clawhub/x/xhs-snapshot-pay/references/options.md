# 参数与调用说明

> **何时读**：需要确认枚举取值、拼完整命令参数时再读。日常选命令以 `SKILL.md` 为准；口语 → flag 见 [routing.md](routing.md)。

命令在技能目录下执行。stdout 是一份 JSON 信封，字段见 `assets/*.schema.json`。这里只说明输入和该选哪个命令。

没有关键词或链接时先问，不要空跑。短链 `xhslink.com` / `xhslink.cn` 的 `/m/*`、`/o/*` 不能从外形判断是笔记还是主页，先问用户。不带 `www` 的 `xiaohongshu.com` 会补成 `www`。协议和主机名不区分大小写。含空格的关键词要放在一对引号里。

`--url` 支持**整段粘贴小红书 App 分享文案**：会从任意位置抽取 `xiaohongshu.com` / `xhslink` 链接（保留 `xsec_token` 等 query），并剥掉「复制打开小红书」一类尾部中文。**裸 24 位 id 不接受**（笔记与博主无法区分）；博主可用 **29 位** `user_id`，或一律给完整链接。

`--json-args` 可与命令行 flag 混用：**以命令行最终解析结果为准**（后出现的覆盖先前的）；付费重试请看 stdout 里的 `request`，不要凭记忆拼参。`--out-trade-no` / `--url` / `--keyword` / `--expired_at` 必须带值，裸 flag 会在付钱前失败。

付费版条数：搜索 ≤16，作品 ≤16，评论 ≤9。非法枚举或越界数量会在付钱前失败，不会改成默认值。

## 1. 先选命令

| 任务 | 脚本 | 最少输入 | 付费 body `action` |
| --- | --- | --- | --- |
| 按关键词搜公开笔记 | `scripts/search-cli.js` | `keyword` | `xhs_search` |
| 看一篇笔记的正文和互动 | `scripts/detail-cli.js` | 笔记完整 `url`（或短链） | `xhs_detail` |
| 看一个博主的信息或笔记 | `scripts/post-cli.js` | 主页完整 `url`（或短链），或 29 位 `user_id` | `xhs_post` |
| 只拉一篇笔记的评论 | `scripts/comment-cli.js` | 笔记完整 `url`（或短链） | `xhs_comment` |

详情不返回评论。正文和评论都要时，先跑详情，再跑评论。每一步独立支付 0.20 元。

## 2. 关键词搜索

```bash
node scripts/search-cli.js --keyword "夏季穿搭" [选项]
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--keyword` | 搜索关键词，必填 | 1–50 个字符。不能是链接，不含 `< > " '`。控制字符和 emoji 会先去掉 |
| `--type` | 内容类型 | `0` 全部（默认），`1` 视频，`2` 图文 |
| `--sort` | 排序 | `0` 综合（默认），`1` 最新，`2` 最多点赞，`3` 最多评论，`4` 最多收藏 |
| `--time` | 发布时间 | `0` 全部（默认），`1` 一天内，`2` 一周内，`3` 半年内 |
| `--limit` | 返回数量 | `1–16`，默认 `16` |
| `--out-trade-no` | 支付单号 | 付完后重试时带上 |
| `--dry-run` | 只校验 | 不下单 |
| `--help` `-h` | 帮助 | 无 |

`--time 2` 是一周内，不是 2 天。`--sort 2` 是最多点赞，不是最新。

`results` 是笔记数组。互动数常为字符串。用 `id` 拼 `https://www.xiaohongshu.com/explore/{id}`，有 `xsec_token` 时加上 `?xsec_token=`。

## 3. 笔记详情

```bash
node scripts/detail-cli.js --url "https://www.xiaohongshu.com/explore/xxx?xsec_token=yyy"
```

| 参数 | 说明 | 取值 |
| --- | --- | --- |
| `--url` | 笔记链接或笔记 id，必填 | 见下方，最长约 255 字符 |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

支持：

- `https://www.xiaohongshu.com/explore/{id}`
- `https://www.xiaohongshu.com/discovery/item/{id}`
- `https://xhslink.com/o/*`、`https://xhslink.cn/o/*`
- `https://xhslink.com/m/*`、`https://xhslink.cn/m/*`
`http://` 会改成 `https://`，不带 `www` 的域名会补上 `www`。博主主页不要传给这个脚本。不要只传裸 24 位 id。

`results` 是一个对象：正文、互动、图片、视频、标签等，不含评论。见 [fields.md](fields.md)。

## 4. 博主笔记

```bash
node scripts/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx?xsec_token=yyy" --limit 16
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 博主主页或 `user_id`，必填 | 最长约 300 字符 |
| `--limit` | 笔记数量 | `0–16`（0 = 只要博主互动数据），默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

支持 `https://www.xiaohongshu.com/user/profile/{user_id}`、第 3 节里的四类短链，以及 **29 位**十六进制 `user_id`。裸 24 位 id 不接受。

`limit` 为 0：只要博主信息和互动数据。大于 0：取笔记列表。不传 `--limit` 默认为 10，会返回作品。只要粉丝数据时请显式传 `--limit 0`。

`results` 是对象：`user` + `note[]`。

## 5. 笔记评论

```bash
node scripts/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --limit 9
node scripts/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --expired_at 30
node scripts/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --expired_at "2026-10-01 12:00:00"
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 笔记链接，必填 | explore / discovery/item / 短链；不要裸 24 位 id |
| `--expired_at` / `--expire` | 评论时间过滤 | 见下方双语义说明 |
| `--limit` | 评论数量 | `1–9`，默认 `9` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

`expired_at` **双语义**（过滤时间，不是页码）：

| 传入 | 含义 | 写入 `request.expired_at` |
| --- | --- | --- |
| 不传 | 按北京时间近 6 年换算成一个截止时间点 | 形如 `YYYY-MM-DD 00:00:00`（已换算，不是空） |
| 纯数字 `1–2190` | 往前推 N 天 | 原样字符串，如 `"30"` |
| `YYYY-MM-DD HH:mm:ss` | 北京时间墙钟截止点（不早于 2000-01-01、不能未来） | 原样日期时间 |

勿传 Unix 时间戳。付完重试必须沿用第一次 `request.expired_at`，不要重新「不传」以免跨日默认值变化导致 `BODY_MISMATCH`。`results` 是评论数组，含一层 `sub_comments`。

## 6. 执行前

1. Node.js 18+
2. 无需 `GUAIKEI_API_TOKEN`
3. 输入是关键词、笔记链接或博主链接中的一种
4. 平台是小红书
5. 宿主具备微信支付能力（见 `SKILL.md`）

## English

Four commands: search (`xhs_search`), posts (`xhs_post`), detail (`xhs_detail`), comments (`xhs_comment`). Caps: search 16 (default 16), posts 16 (default 10), comments 9 (default 9). Use `--limit 0` on posts for profile counts only. Bare 24-hex ids are rejected; 29-hex user ids are OK for posts. Illegal enums fail before payment. URLs keep `xsec_token`. Mix `--json-args` with flags using the final `request`. Comments without `--expired_at` get a Beijing-time ~6-year cutoff written into `request`; reuse it on paid retry.
