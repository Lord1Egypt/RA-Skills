# 快手洞察与竞品分析助手 完整选项参数说明

命令在技能目录下执行。stdout 是一份 JSON 信封，字段见 `assets/*.schema.json`。非法枚举和越界数量会直接失败，不会改成默认值。四个命令都支持 `--save`、`--dry-run`、`--id`、`--max-wait`。`--save` 会把成功和空结果写入本地日志。`--id` 可单独出现，不可与业务参数混用。`--version` 与 `--doctor` 只能单独使用，与其它参数混用 → `INVALID_ARGS`。`--` 结束选项，其后只接受位置参数；负号关键词写成 `--keyword=-AI`，或把选项放在 `--` 之前，例如 `--dry-run -- -AI`。

短参数大小写都可以，下面用小写。

## 🔎 关键词搜索

| 参数 | 缩写 | 作用 | 可选值 | 必填 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `--keyword` | `-k` | 搜索关键词 | 1-50 个字符，不能是链接，不含 `< > " '` | 是 | |
| `--sort` | `-s` | 排序方式 | 0 综合 / 1 最新发布 / 2 最多点赞 | 否 | 0 |
| `--time` | `-t` | 时间范围 | 0 不限 / 1 近 1 日 / 7 近 7 日 / 30 近 1 月 | 否 | 0 |
| `--duration` | `-d` | 视频时长 | 0 不限 / 1 1 分钟内 / 2 1-5 分钟 / 3 超过 5 分钟 | 否 | 0 |
| `--limit` | `-l` | 获取数量 | 1-10000（**包月 Token 实际最多 30**） | 否 | 10 |
| `--id` | | 续查任务 uuid | 36 位 uuid；与业务参数互斥 | 否 | |

```bash
node scripts/kuaishou/search-cli.js --keyword "AI 教程"
node scripts/kuaishou/search-cli.js --keyword "AI" --sort 2
node scripts/kuaishou/search-cli.js --keyword "AI 模型" --sort 1 --time 7 --limit 20
node scripts/kuaishou/search-cli.js --id 123e4567-e89b-42d3-a456-426614174000
```

> **套餐双上限**：技能硬上限 10000（按量）。包月 Token 超限返回 `PLAN_LIMIT`：搜索 ≤30，作品 ≤50，评论 ≤60。热榜没有包月条数上限。

## 🦸 博主作品

| 参数 | 缩写 | 作用 | 可选值 | 必填 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `--url` | `-u` | 主页链接或数字 user_id | 最长 255 | 是 | |
| `--sort` | `-s` | 排序方式 | 0 最新 / 1 最热 | 否 | 1 |
| `--limit` | `-l` | 获取作品数量 | 0-10000（**包月最多 50**；0 只要博主信息和互动数据） | 否 | 10 |
| `--id` | | 续查任务 uuid | 36 位 uuid；与业务参数互斥 | 否 | |

接受：

- `https://www.kuaishou.com/profile/3x...`
- 搜索结果里的 `user.user_id`（纯数字）或 `user.url`

不接受裸的 `3x` 视频 id，也不接受 `v.kuaishou.com`。这里的 `--sort 0` 才是最新，和搜索命令不同。

```bash
node scripts/kuaishou/post-cli.js --url "https://www.kuaishou.com/profile/3xabc" --sort 0 --limit 20
node scripts/kuaishou/post-cli.js --url 123456 --limit 0
```

## 💬 作品评论

| 参数 | 缩写 | 作用 | 可选值 | 必填 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `--url` | `-u` | 视频链接或视频 id | 最长 255 | 是 | |
| `--limit` | `-l` | 获取评论数量 | 1-10000（**包月最多 60**） | 否 | 10 |
| `--id` | | 续查任务 uuid | 36 位 uuid；与业务参数互斥 | 否 | |

接受：

- `https://www.kuaishou.com/short-video/3x...`
- `https://v.kuaishou.com/...`
- `3x` 开头的视频 id

不接受博主主页和纯数字 user_id。

```bash
node scripts/kuaishou/comment-cli.js --url "https://www.kuaishou.com/short-video/3xabc" --limit 40
node scripts/kuaishou/comment-cli.js --url 3xabc --limit 40
```

## 热榜

| 参数 | 缩写 | 作用 | 可选值 | 必填 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `--category` | `-c` | 热榜类目 | `default` 热榜 / `fun` 文娱 / `social` 社会 / `useful` 有用 / `challenge` 挑战 | 否 | `default` |
| `--id` | | 续查任务 uuid | 36 位 uuid；与业务参数互斥 | 否 | |

无业务参数也可直接跑。只接受上表英文键，大小写敏感。中文别名、其它值或 `FUN` 会直接失败，不会改成 `default`。热榜没有 `--limit`，也没有包月条数上限。未开通该接口时为 `AUTH_ERROR`。

```bash
node scripts/kuaishou/hot-cli.js
node scripts/kuaishou/hot-cli.js --category fun
node scripts/kuaishou/hot-cli.js --id 123e4567-e89b-42d3-a456-426614174000
```

## 等待上限

| 参数 | 作用 | 可选值 | 必填 | 默认值 |
| --- | --- | --- | --- | --- |
| `--max-wait` | 本次命令最长等待 | 10–900 的整数秒 | 否 | 120 |

四个命令都支持。从命令开始计时，到时仍未完成返回 `TIMEOUT` 与 `request.id`。首次创建请求最多占 20 秒；设为 10–19 秒且网络卡住时，总耗时可能到约 20 秒。轮询间隔 2、4、8 秒，之后每 10 秒一次。可与 `--id` 同用。`--json-args` 里写 `max_wait`。

```bash
node scripts/kuaishou/search-cli.js --keyword "AI" --max-wait 60
node scripts/kuaishou/search-cli.js --id 123e4567-e89b-42d3-a456-426614174000 --max-wait 60
```
