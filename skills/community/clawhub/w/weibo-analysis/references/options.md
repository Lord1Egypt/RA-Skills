# 参数取值

只在拼参或核对枚举时读。

## 热搜 `hot-cli.js`

| flag | 默认 | 允许 |
| --- | --- | --- |
| `--category` / `-c` | `realtimehot` | `realtimehot` 实时、`fun` 文娱、`social` 社会、`sportnav` 体育、`lifenav` 生活、`gamenav` ACG、`technologynav` 科技 |
| `--id` | 无 | 36 位任务 uuid；可单独出现，不可与 `--category` 混用 |

省略类目 = 实时热搜。写出不在表内的值 → `INVALID_ARGS`，不会改回 `realtimehot`。空参创建默认实时热搜；`--id` 只续查，不会因为默认类目而再创建。

## 搜索 `search-cli.js`

| flag | 默认 | 允许 |
| --- | --- | --- |
| `--keyword` / `-k` | 创建时必填 | 1-50 字；不能是链接；不含 `< > " ' &` |
| `--search-type` / `-s` | `1` | `1` 综合、`2` 实时、`3` 用户、`4` 视频、`5` 热门、`6` 话题、`7` 超话 |
| `--limit` / `-l` | `10` | 整数 1-10000。包月实际最多 30 |
| `--id` | 无 | 36 位任务 uuid；可单独出现，不可与关键词等业务参数混用 |

只接受上表 1-7。不要传采集侧其它数字。关键词以 `-` 开头时写成 `--keyword=-AI`，或把选项放在 `--` 之前，例如 `--dry-run -- -AI`。`--` 表示后面全是位置参数，不能再跟 `--dry-run` / `--save` 等选项。

## 博主微博 `post-cli.js`

| flag | 默认 | 允许 |
| --- | --- | --- |
| `--url` / `-u` | 创建时必填 | 纯数字 UID（≥5 位），或 `weibo.com/u/{uid}`、`m.weibo.cn/u/{uid}`、`weibo.com/{uid}`；1-255 字 |
| `--limit` / `-l` | `10` | 整数 0-10000。`0` 只要博主资料。包月实际最多 30 |
| `--id` | 无 | 36 位任务 uuid；可单独出现，不可与 `--url` / `--limit` 混用 |

花名主页、正文 `detail` / `status` 链接 → `INVALID_URL`。非法数量直接失败。

## 评论 `comment-cli.js`

| flag | 默认 | 允许 |
| --- | --- | --- |
| `--url` / `-u` | 创建时必填 | 数字 mid、`https://t.cn/*`，或 `weibo.com/<uid>/<mid>`、`weibo.com/detail/<mid>`、`weibo.com/status/<mid>`、`m.weibo.cn/detail/<mid>`、`m.weibo.cn/status/<mid>`；1-255 字。推荐数字 mid |
| `--sort` / `-s` | `0` | `0` 按热度、`1` 按时间 |
| `--limit` / `-l` | `10` | 整数 1-10000。包月实际最多 50 |
| `--id` | 无 | 36 位任务 uuid；可单独出现，不可与链接等业务参数混用 |

主页 `weibo.com/u/{uid}` 走博主微博命令，不要当评论入参。

## 共用

- `--max-wait`：本次命令最长等待，10–900 秒，默认 120。从命令开始计时，到时仍未完成返回 `TIMEOUT` 与 `request.id`。首次创建请求最多占 20 秒；设为 10–19 秒且网络卡住时，总耗时可能到约 20 秒。轮询间隔 2、4、8 秒，之后每 10 秒一次。可与 `--id` 同用。
- `--save`：把成功或空结果（`status=empty`）的完整信封写入本地日志。也可设环境变量 `GUAIKEI_ENABLE_LOG=1`。
- `--json-args`：一个 JSON 对象，键名是 `category` / `keyword` / `search_type` / `url` / `sort` / `limit` / `id` / `max_wait` / `save` / `dry_run`，与其它 flag 互斥。续查用 `{"id":"<uuid>"}`。
- `--help` / `-h`：只打印帮助，退出码 0，不请求接口。
- `--version` / `-V` / `--doctor`：版本 / 自检，不创建任务。只能单独使用，与 `--json-args`、`--dry-run` 或其它参数混用 → `INVALID_ARGS`。`--doctor` 通过不代表 TOKEN 有效或余额充足。
- `--`：结束选项。其后只接受位置参数。搜索负号关键词写成 `--keyword=-AI`，或 `--dry-run -- -AI`。`--` 之后不能再写 `--dry-run` / `--save` 等选项。
