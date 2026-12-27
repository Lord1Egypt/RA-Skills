# 参数与调用说明

> **何时读**：需要确认枚举取值、拼完整命令参数时再读。日常选命令以 `SKILL.md` 为准；口语 → flag 见 [routing.md](routing.md)。

命令在技能目录下执行。stdout 是一份 JSON 信封，字段见 `assets/*.schema.json`。这里只说明输入和该选哪个命令。

没有关键词或链接时先问，不要空跑。`http://` 会改成 `https://`。不带 `www` 的 `kuaishou.com` 会补成 `www`。协议和主机名不区分大小写，id 保持原样。含空格的关键词要放在一对引号里。

`--url` 支持**整段粘贴快手分享文案**：会从任意位置抽取 `kuaishou.com` / `v.kuaishou.com` 链接，并去掉 query/hash。裸 `3x` 未说明用途时先追问；评论命令在已选路由后可接受裸 `3x` 视频 id。

`--json-args` 可与命令行 flag 混用：**以命令行最终解析结果为准**；付费重试请看 stdout 里的 `request`。`--out-trade-no` / `--url` / `--keyword` 必须带值，裸 flag 会在付钱前失败。

付费版条数：搜索 ≤30，作品 ≤50，评论 ≤60。非法枚举或越界数量会在付钱前失败，不会改成默认值。

## 1. 先选命令

| 任务 | 脚本 | 最少输入 | 付费 body `action` |
| --- | --- | --- | --- |
| 按关键词搜公开视频 | `scripts/search-cli.js` | `keyword` | `ks_search` |
| 看一个博主的信息或作品 | `scripts/post-cli.js` | 主页 `url` 或纯数字 `user_id` | `ks_post` |
| 只拉一条视频的评论 | `scripts/comment-cli.js` | 视频 `url` / 短链 / `3x` id | `ks_comment` |

## 2. 关键词搜索

```bash
node scripts/search-cli.js --keyword "具身智能" [选项]
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--keyword` | 搜索关键词，必填 | 1–50 个字符。不能是链接，不含 `< > " '`。控制字符和 emoji 会先去掉 |
| `--sort` | 排序 | `0` 综合（默认），`1` 最新发布，`2` 最多点赞 |
| `--time` | 发布时间 | `0` 不限（默认），`1` 近 1 日，`7` 近 7 日，`30` 近 1 月 |
| `--duration` | 视频时长 | `0` 不限（默认），`1` 1 分钟内，`2` 1–5 分钟，`3` 超过 5 分钟 |
| `--limit` | 返回数量 | `1–30`，默认 `10` |
| `--out-trade-no` | 支付单号 | 付完后重试时带上 |
| `--dry-run` | 只校验 | 不下单 |
| `--help` `-h` | 帮助 | 无 |

`--time 7` 是近一周，不是 7 天以外的别的含义。`--sort 1` 是最新；作品命令的 `--sort 1` 是最热，不要混用。

`results` 是视频数组。互动数是数字。用 `id` 或 `url` 交给评论；用 `user.user_id` 或 `user.url` 交给作品。

## 3. 博主作品

```bash
node scripts/post-cli.js --url "https://www.kuaishou.com/profile/3xabc" --limit 20
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 博主主页或纯数字 `user_id`，必填 | 最长 255 |
| `--sort` | 排序 | `0` 最新，`1` 最热（默认） |
| `--limit` | 作品数量 | `0–50`（0 = 只要博主互动数据），默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

支持 `https://www.kuaishou.com/profile/{id}`、搜索结果里的 `user.user_id`（十进制）或 `user.url`。不接受裸 `3x`、不接受 `v.kuaishou.com`、不接受快手号 `kwaiId` / `user.id`。

`results` 是对象 `{ "post": [], "user": {} }`。作品上的互动数是字符串；`user.fan` / `like` / `follow` 是数字。

## 4. 视频评论

```bash
node scripts/comment-cli.js --url "https://www.kuaishou.com/short-video/3xabc" --limit 40
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 视频链接或视频 id，必填 | 最长 255 |
| `--limit` | 评论数量 | `1–60`，默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同搜索 | |

支持：

- `https://www.kuaishou.com/short-video/{id}`
- `https://v.kuaishou.com/...`
- `3x` 开头的视频 id（路由已选定评论时）

不接受博主主页和纯数字 `user_id`。

`results` 是评论数组。

## English

Caps: search ≤30, posts ≤50 (`0` = profile only), comments ≤60. Search `--sort 1` = newest; post `--sort 1` = hottest. Actions: `ks_search` / `ks_post` / `ks_comment`.
