# 参数与调用说明

> **何时读**：需要确认枚举取值、拼完整命令参数时再读。日常选命令以 `SKILL.md` 为准；口语 → flag 见 [routing.md](routing.md)。

命令在技能目录下执行。stdout 是一份 JSON 信封，字段见 `assets/*.schema.json`。这里只说明输入和该选哪个命令。

没有关键词或链接时先问，不要空跑。整段微博分享文案可以，命令会抽出含 `weibo.com/` / `weibo.cn/` 的链接，**保留 query**。含空格的关键词要放在一对引号里。

`--json-args` 可与命令行 flag 混用：**以命令行最终解析结果为准**；付费重试请看 stdout 里的 `request`。`--out-trade-no` / `--url` / `--keyword` / `--category` 必须带值，裸 flag 会在付钱前失败。

付费版条数（对齐包月）：搜索 ≤30，博主微博 ≤30（`0`=只要资料），评论 ≤50；热搜无条数参数。非法枚举或越界数量会在付钱前失败，不会改成默认值。

## 1. 先选命令

| 任务 | 脚本 | 最少输入 | 付费 body `action` |
| --- | --- | --- | --- |
| 看热搜榜 | `scripts/hot-cli.js` | 无（默认实时） | `wb_hot` |
| 按关键词搜公开微博 | `scripts/search-cli.js` | `keyword` | `wb_search` |
| 看一个博主的资料或已发微博 | `scripts/post-cli.js` | 数字 UID 或主页 `url` | `wb_post` |
| 只拉一条微博的评论 | `scripts/comment-cli.js` | 微博正文 `url` | `wb_comment` |

## 2. 热搜

```bash
node scripts/hot-cli.js [--category realtimehot]
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--category` / `-c` | 热搜类目 | `realtimehot` 实时（默认）、`fun` 文娱、`social` 社会、`sportnav` 体育、`lifenav` 生活、`gamenav` ACG、`technologynav` 科技 |
| `--out-trade-no` | 支付单号 | 付完后重试时带上 |
| `--dry-run` | 只校验 | 不下单 |
| `--help` `-h` | 帮助 | 无 |

写出不在表内的值 → `INVALID_ARGS`，不会改回 `realtimehot` 后偷偷执行。

`results` 是热搜数组。向用户摘排名、标题、热度。

## 3. 关键词搜索

```bash
node scripts/search-cli.js --keyword "AI 教程" [选项]
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--keyword` | 搜索关键词，必填 | 1–50 个字符。不能是链接，不含 `< > " ' &` |
| `--search-type` | 搜索类型 | `1` 综合（默认）、`2` 实时、`3` 用户、`4` 视频、`5` 热门、`6` 话题、`7` 超话 |
| `--limit` | 返回数量 | `1–30`，默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同热搜 | |

只接受稠密类型 1–7，不要传采集侧原生码（如 61/64）。非法类型直接失败。

`results` 是数组。综合/实时/热门看正文与互动；用户看 `user`；话题看 `topic`；超话看 `chaohua`。

## 4. 博主微博

```bash
node scripts/post-cli.js --url "6105713761" --limit 20
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 博主 UID 或主页，必填 | 纯数字 UID（≥5 位）、`weibo.com/u/{uid}`、`m.weibo.cn/u/{uid}`、`weibo.com/{uid}`；最长 255 |
| `--limit` | 微博数量 | `0–30`（`0` = 只要博主资料），默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同热搜 | |

花名主页（如 `weibo.com/n/...`）、正文 `detail` / `status` / `uid/mid` 链接 → `INVALID_ARGS`。校验通过后**原样提交**入参（可含 query），不改写成纯 UID。

`results` 是对象 `{ "post": [], "user": {} }`。`limit=0` 时主要看 `user`；`limit>0` 时看 `post[]`。

## 5. 微博评论

```bash
node scripts/comment-cli.js --url "https://weibo.com/detail/123" --limit 20
```

| 参数 | 说明 | 取值 / 默认 |
| --- | --- | --- |
| `--url` | 微博链接，必填 | 含 `weibo.com/` 或 `weibo.cn/`，最长 255；保留 query |
| `--sort` | 排序 | `0` 按热度（默认）、`1` 按时间 |
| `--limit` | 评论数量 | `1–50`，默认 `10` |
| `--out-trade-no` / `--dry-run` / `--help` | 同热搜 | |

常见链接：`weibo.com/<uid>/<mid>`、`weibo.com/detail/<mid>`、`weibo.com/status/<mid>`、`m.weibo.cn/detail/<mid>`、`m.weibo.cn/status/<mid>`。用户主页不是评论入参。

`results` 是评论数组。

## English

Caps (monthly-plan aligned): search ≤30, posts ≤30 (`0` = profile only), comments ≤50; hot has no limit. Search types 1–7 only. Actions: `wb_hot` / `wb_search` / `wb_post` / `wb_comment`. Comment URLs keep query; post accepts UID or profile paths only.
