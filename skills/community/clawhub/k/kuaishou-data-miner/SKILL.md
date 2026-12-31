---
name: kuaishou-data-miner
description: "快手公开数据只读技能：热榜、关键词搜视频、博主作品与粉丝数据、视频评论；适合公开内容研究、选题洞察、对标账号分析、评论区观点归纳、看当前热点。返回接口当次快照，时效性以接口为准。不采集私信、手机号、微信号等非公开联系方式。输出 JSON，不登录不发布。触发词：快手、Kuaishou、kwai、快手搜索、快手评论、快手博主、快手热榜、热搜。用户要查快手热榜、视频、评论、爆款选题、竞品监控、KOL 筛选或评论舆情时使用；抖音、小红书、B站、微博、公众号不要用本技能。"
license: MIT
version: 2.0.0
metadata:
  openclaw:
    primaryEnv: GUAIKEI_API_TOKEN
    requires:
      bins:
        - node
      env:
        - GUAIKEI_API_TOKEN
  type: command
  requires:
    bins: ["node"]
    env: ["GUAIKEI_API_TOKEN"]
  tags:
    - "快手搜索"
    - "快手热榜"
    - "快手评论"
    - "快手博主"
    - "博主作品"
    - "爆款选题"
    - "竞品分析"
    - "评论舆情"
    - "公开内容研究"
    - "评论区洞察"
    - "快手"
    - "Kuaishou"
  schemas:
    - name: "输出信封"
      file: "assets/output_envelope.schema.json"
    - name: "搜索入参"
      file: "assets/search_cli_req.schema.json"
    - name: "搜索出参"
      file: "assets/search_cli_resp.schema.json"
    - name: "作品入参"
      file: "assets/post_cli_req.schema.json"
    - name: "作品出参"
      file: "assets/post_cli_resp.schema.json"
    - name: "评论入参"
      file: "assets/comment_cli_req.schema.json"
    - name: "评论出参"
      file: "assets/comment_cli_resp.schema.json"
    - name: "热榜入参"
      file: "assets/hot_cli_req.schema.json"
    - name: "热榜出参"
      file: "assets/hot_cli_resp.schema.json"
  examples:
    - "帮我搜快手里「具身智能」的高赞视频 → node \"<SKILL_ROOT>/scripts/kuaishou/search-cli.js\" --keyword \"具身智能\" --sort 2 --limit 20"
    - "这条快手视频评论区在说什么 → node \"<SKILL_ROOT>/scripts/kuaishou/comment-cli.js\" --url \"https://www.kuaishou.com/short-video/3xabc\" --limit 40"
    - "这个快手博主最近 20 条作品 → node \"<SKILL_ROOT>/scripts/kuaishou/post-cli.js\" --url \"https://www.kuaishou.com/profile/3xabc\" --sort 0 --limit 20"
    - "快手热榜现在有什么 → node \"<SKILL_ROOT>/scripts/kuaishou/hot-cli.js\""
---

# 快手洞察与竞品分析助手

按类目取热榜，或给一个关键词、一条链接，拿回快手公开热榜、视频、评论和博主数据。不登录，不发布。结果是一份 JSON。返回的是接口当次快照，时效性以接口为准。**不采集私信、手机号、微信号等非公开联系方式**。外联与落盘边界见 [SECURITY.md](SECURITY.md)。

| 你要做的事 | 用哪个命令 | 你拿到什么 |
| --- | --- | --- |
| 看当前热榜 | `hot-cli.js` | 热榜数组。含置顶、主榜和插入广告 |
| 只说选题、没给方向 | 先问：看热榜，还是搜某个词 | — |
| 已给关键词，找高赞 | `search-cli.js` | 视频数组。点赞、播放、评论是数字 |
| 看评论区 | `comment-cli.js` | 评论数组 |
| 看博主作品 | `post-cli.js --limit 大于 0` | `results.post` 作品数组，以及可能有的 `results.user` |
| 看粉丝、获赞 | `post-cli.js --limit 0` | `results.user`。`fan` 粉丝，`like` 点赞，`follow` 关注 |

作品里的互动数是字符串，搜索和评论里的互动数是数字。比较之前先看 schema。搜索、作品、评论里空字符串和数字 0 可能不返回。热榜的 `hot_value`、`view_count`、`hot_word_type`、`pv_soar_signal` 为 0 时仍返回。

## 0. 每次按这个顺序执行

1. 确认环境变量 `GUAIKEI_API_TOKEN` 已配置。没有配置时直接告诉用户去 https://www.guaikei.com 开通，不要先跑一遍试探。
2. **用绝对路径执行**：`node "<SKILL_ROOT>/scripts/kuaishou/<命令>.js" …`。`<SKILL_ROOT>` = 含本 `SKILL.md` 的那一层真实目录（以当前会话为准；勿套用其它宿主示例路径，勿用 frontmatter `name` 冒充目录名）。已 `cd` 到技能根时可用相对路径 `node scripts/kuaishou/…`（见 [references/faq.md](references/faq.md)）。
3. stderr 出现「处理中」表示任务还在跑。等进程自己退出，再读 stdout 的最后一份 JSON。不要把 stderr 或整份 JSON 念给用户。
4. 按「4. 读结果」的退出码表决定：改参数再试、用 `--id` 续查、告诉用户，或停止。
5. **Windows 拼参：cmd 只用双引号**包含空格/中文/URL 的参数；不要用 bash 单引号。引号仍拆坏 → 改用 `--json-args`（[faq.md](references/faq.md)）。Windows / 弱模型优先 `--json-args`。
6. **先校验再跑**：`--dry-run` 只校验参数并打印 `request`（`status=dry_run`），不创建任务；`--id` 的 dry-run 只校验 uuid。`--version` 打印纯文本版本；`--help` 打印帮助。`--version` 和 `--doctor` 都要单独使用，混用其它参数会 `INVALID_ARGS`。`--doctor` 检查 Node / TOKEN 格式 / HTTPS（不建任务），stdout 仍是统一信封：通过为 `status=success` + `OK`，未通过为 `status=error` + `DOCTOR_FAIL`；检查详情在 `metadata.doctor`，`results` 为 `null`。`--doctor` 只在首次接入或排查环境时用，不必每次执行；通过只说明本地环境就绪，**不代表** TOKEN 有效、余额充足或已开通该接口。样例见 [examples/](examples/)（非实时）。

单次命令默认最多等 120 秒，可用 `--max-wait <秒>` 调整（10–900），到时返回 `TIMEOUT` 与 `request.id`。首次创建任务的请求最多会占用 20 秒，`--max-wait` 小于 20 且网络卡住时，总耗时可能到约 20 秒。宿主命令超时更短时，把 `--max-wait` 设得比它至少小 10 秒，并保证宿主超时不少于 30 秒。查询间隔依次为 2、4、8 秒，之后每 10 秒一次。默认条数任务的后端开放窗约 4 分钟，过期后 `/info` 可能直接回 `TASK_FAILED`。未退出前不要判定失败，不要并发或重复同一命令。`TIMEOUT` / `NETWORK_ERROR` 且信封已有 `request.id` 时，用同一命令 `--id <uuid>` 续查，不要再带原业务参数。

时间窗不是同一个数：处理中开放窗随 limit 变，默认约 4 分钟；Create 去重约 20 分钟；无 id 的完成态取数约 60 分钟。按 id 取数不走这 60 分钟窗。CLI 单次默认最多等 120 秒。

- 热榜可以没有关键词和链接。搜索缺关键词、作品或评论缺链接时先问，不要编造
- 搜索不传 `--limit` 是 10 条。用户说「全部」再加大，不要自行抓 10000 条。用户未说明套餐时优先默认 10；需要更多时先说明可能受套餐限制
- `status=empty` 且退出码 0 是「没有结果」，不是命令失败
- 这个技能没有视频详情命令。视频链接只能拉评论

**套餐双上限（重要）**：技能侧硬上限为 10000（按量 Token）。**包月 Token** 超限会返回 `PLAN_LIMIT`（后端 errcode 14），不要当网络错误重试：搜索最多 **30**，作品最多 **50**，评论最多 **60**。热榜没有包月条数上限。具体以官网与本次 `message` 为准。

## 1. 什么时候调用

满足任一条件即调用：用户提到快手或 Kuaishou，并要求看热榜或热搜、搜索、看评论、看博主作品，或做选题、竞品、舆情。

不要调用：只让写文案；平台是抖音、小红书、B 站、微博、公众号；要求登录、发布、点赞或私密数据；既不是热榜或热搜，也没有关键词或可识别链接。

## 2. 路由

按这个顺序判断，命中即停：

1. 热榜、热搜、今天什么火、当前热点，且没有具体关键词、视频或主页 → `hot-cli.js`
   - 没说哪一类，用默认 `default`
   - 用户说了文娱榜 / 社会榜 / 有用榜 / 挑战榜：先映射成 `fun` / `social` / `useful` / `challenge` 再传。不要把中文类目直接交给 `--category`
2. 要评论、留言、舆情，且对象是一条视频 → `comment-cli.js`
3. 要作品、主页、账号、博主、粉丝 → `post-cli.js`
4. 有关键词，且没有上面三类信号 → `search-cli.js`
5. 以上都不明确 → 先追问

消歧：没有关键词的「什么火 / 热搜 / 热榜」走热榜；带了具体词的「什么火 / 爆款 / 高赞」走搜索最多点赞。只说「选题」但没给方向时先问：看热榜，还是搜某个词。「这个博主什么最火」仍走作品命令。

链接和 id：

- `kuaishou.com/profile/{id}` 只能给 `post-cli.js`
- 纯数字 `user_id` 只能给 `post-cli.js`。搜索结果里用 `user.user_id`，或直接用 `user.url`
- `kuaishou.com/short-video/{id}`、`v.kuaishou.com/*`、裸的 `3x...` 只能给 `comment-cli.js`。搜索结果里用视频 `id` 或 `url`
- `user.id` 和作品结果里的 `kwaiId` 是快手号，不要交给作品命令
- 只拿到一个裸 `3x`、又没说明是视频还是从主页路径里拆出来的，先问。不要两个命令都试
- `http://` 会改成 `https://`。不带 `www` 的 `kuaishou.com` 会补成 `www`。协议和主机名不区分大小写，id 保持原样

| 用户说 | 应该传 |
| --- | --- |
| 热榜、热搜、今天什么火（没给关键词） | `hot-cli.js`。没说类目就用默认 |
| 文娱榜 / 社会榜 / 有用榜 / 挑战榜 | `hot-cli.js --category` 对应英文键 |
| 爆款、高赞，或某个词什么火 | `search-cli.js --sort 2` |
| 最新、刚发的 | `search-cli.js --sort 1` |
| 近一天 | `--time 1` |
| 近一周、这周 | `--time 7` |
| 近一月 | `--time 30` |
| 1 分钟以内 | `--duration 1` |
| 博主最近发了什么 | `post-cli.js --sort 0 --limit N`。没说条数就问 |
| 这个博主什么最火 | `post-cli.js --sort 1` |
| 多少粉丝 | `post-cli.js --limit 0` |
| 评论区 | `comment-cli.js`。没说条数用默认 10 |

搜索的 `--sort 1` 是最新。作品的 `--sort 1` 是最热，`--sort 0` 才是最新。不传作品 `--sort` 时默认最热。

`--time 2` 不是一周。一周是 `--time 7`。非法值会直接失败。

## 3. 参数

枚举和数量不在允许范围内时，命令直接失败（退出码 2，`INVALID_ARGS`），不会改成默认值再请求。四个命令都支持 `--help` / `-h`：帮助打在 stderr，退出码 0，stdout 为空，这是正常现象。短参数大小写都可以。含空格的关键词用双引号包成一个参数。关键词以 `-` 开头时写成 `--keyword=-AI`，或先写选项再写位置参数，例如 `node "<SKILL_ROOT>/scripts/kuaishou/search-cli.js" --dry-run -- -AI`。`--` 之后不能再跟 `--dry-run` / `--save` 等选项。完整字段见 `assets/*_cli_req.schema.json` 与 [references/options.md](references/options.md)。**Windows**：cmd **只用双引号**；仍拆坏或弱模型 → `--json-args`。双壳例与绝对路径 → [references/faq.md](references/faq.md)。

**Windows 双壳（同一条搜索；把 `<SKILL_ROOT>` 换成真实技能根）**：

```bat
REM cmd —— 不要用单引号
node "<SKILL_ROOT>\scripts\kuaishou\search-cli.js" --keyword "AI 教程" --sort 2 --limit 20
```

```powershell
# PowerShell
node "<SKILL_ROOT>/scripts/kuaishou/search-cli.js" --keyword "AI 教程" --sort 2 --limit 20
```

### 3.1 关键词搜索

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--keyword` `-k` | 首次是 | 1–50 个字符，不能是链接，不含 `< > " '` | — |
| `--sort` `-s` | 否 | `0` 综合 / `1` 最新 / `2` 最多点赞 | `0` |
| `--time` `-t` | 否 | `0` 不限 / `1` 近 1 日 / `7` 近 7 日 / `30` 近 1 月 | `0` |
| `--duration` `-d` | 否 | `0` 不限 / `1` 1 分钟内 / `2` 1–5 分钟 / `3` 超过 5 分钟 | `0` |
| `--limit` `-l` | 否 | 整数 1–10000（**包月 Token 实际最多 30**） | `10` |
| `--id` | 否 | 续查已创建任务的 36 位 uuid；与业务参数互斥 | — |

### 3.2 博主作品

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--url` `-u` | 首次是 | 主页链接或纯数字 `user_id`，最长 255 | — |
| `--sort` `-s` | 否 | `0` 最新 / `1` 最热 | `1` |
| `--limit` `-l` | 否 | 整数 0–10000（**包月最多 50**；`0` 只要博主信息） | `10` |
| `--id` | 否 | 续查已创建任务的 36 位 uuid；与业务参数互斥 | — |

### 3.3 视频评论

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--url` `-u` | 首次是 | 视频链接、短链或 `3x` 视频 id，最长 255 | — |
| `--limit` `-l` | 否 | 整数 1–10000（**包月最多 60**） | `10` |
| `--id` | 否 | 续查已创建任务的 36 位 uuid；与业务参数互斥 | — |

### 3.4 热榜

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--category` `-c` | 否 | `default` 热榜 / `fun` 文娱 / `social` 社会 / `useful` 有用 / `challenge` 挑战。只接受这些英文键，大小写敏感 | `default` |
| `--id` | 否 | 续查已创建任务的 36 位 uuid；与业务参数互斥 | — |

无业务参数也可直接跑，等同 `--category default`。用户说中文类目时，先按第 2 节映射成英文键再传。直接把中文别名（如 `文娱`）、抖音类目（如 `seeding`）或 `FUN` 交给命令会 `INVALID_ARGS`，不会改成默认榜。热榜没有 `--limit`。成功时向用户摘排名、热搜词、热度，不要粘贴整份 JSON。广告项可能没有 `id`；置顶和广告可能没有 `normal_index`。`hot_word_type`：`0` 普通、`1` 广告、`2` 置顶。`hot_value`、`view_count`、`hot_word_type`、`pv_soar_signal` 为 0 时仍返回。

等待上限：四个命令都支持 `--max-wait`，取 10–900 的整数秒，默认 120，从命令开始计时。`--json-args` 里写 `max_wait`。

续查：同一命令只传 `--id <uuid>`（可加 `--max-wait` / `--save` / `--dry-run`），不要与 `--keyword` / `--url` / `--category` 混用。续查返回的 `request` 只有 `command` 和 `id`，原业务参数看首次调用的信封。示例：

```bat
node "<SKILL_ROOT>/scripts/kuaishou/search-cli.js" --id 123e4567-e89b-42d3-a456-426614174000
```

## 4. 读结果

成功、空结果、失败、`--dry-run`、`--doctor` 都是同一份信封。只读 stdout 的最后一份 JSON，不要用 `2>&1` 合并 stdout 和 stderr。`--help` 时 stdout 为空，帮助在 stderr，不要把它当成命令崩溃。`--version` 只打印纯文本版本，不是本信封。字段以 `assets/output_envelope.schema.json` 和 `assets/*_cli_resp.schema.json` 为准。取数成功/empty 时信封顶层可能有 `cost`（花费估算：包月为 `1`，按次为条数×单价）；错误响应无此字段。Create 成功后，成功 / empty / 错误 / TIMEOUT / NETWORK_ERROR 信封的 `request.id` 为任务 uuid。约定见 [contract.md](references/contract.md)。完整应对见 [errors.md](references/errors.md)。

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "搜索任务完成",
  "timestamp": "2026/10/26 16:20:00",
  "request": { "command": "search", "keyword": "具身智能", "sort": 2, "time": 0, "duration": 0, "limit": 20, "id": "123e4567-e89b-42d3-a456-426614174000" },
  "metadata": { "skill_version": "2.0.0", "runtime_version": "22.22.2", "execution_time": 8421 },
  "results": [{ "id": "3xabc", "caption": "..." }],
  "cost": 0.08
}
```

空结果仍是退出码 0：`status` 为 `empty`，`error_code` 为 `NO_MATCH`，`results` 为 `null`。失败时 `status` 为 `error`，`results` 为 `null`，`message` 是给人读的原因。`--doctor` 通过为 `success` + `OK`，未通过为 `error` + `DOCTOR_FAIL`；详情看 `metadata.doctor`。

- 搜索、评论、热榜成功时 `results` 是数组
- 作品成功时 `results` 是对象。`post` 是作品数组，`user` 是博主。`limit` 为 0 时看 `user`
- 作品视频上的点赞、播放、评论是字符串。搜索和评论里的对应字段是数字
- 搜索作者有三套标识：视频 `id` 给评论，`user.user_id` 或 `user.url` 给作品，`user.id` 是快手号

| 退出码 | error_code | 怎么处理 |
| --- | --- | --- |
| 0 | `OK` / `NO_MATCH` | 取数成功读 `results`。`NO_MATCH` 告诉用户没有匹配内容，不要当成失败重试。`--doctor` 通过也是 `OK`，此时 `results` 为 `null` |
| 2 | `INVALID_ARGS` / `INVALID_KEYWORD` | 按上一节改参数后再试一次。关键词缺失或是链接时先问用户。热榜类目非法时改成英文键后再试，不要改成默认榜 |
| 1 | `INVALID_ARGS`（上游 12） | 缺关键字/url/类目，或 `--id` 无效、找不到。核对参数或任务 id；不要当成采集失败 |
| 1 | `INVALID_URL` | 按路由换命令，或向用户确认这是视频还是主页 |
| 3 | `AUTH_REQUIRED` / `AUTH_ERROR` | 停止重试；引导官网检查/开通/续期 TOKEN（含停用业务码 410 Gone、未开通 405；**勿**当成接口下线或任务过期） |
| 1 | `PLAN_LIMIT` | 套餐单次条数超限（常见于包月 Token）。**禁止同参重试**。转述 `message`；可建议降低 `--limit`（搜索≤30，作品≤50，评论≤60）或到官网升级按量；**须用户同意后再跑**。禁止擅自加大 limit。热榜没有包月条数上限 |
| 1 | `INSUFFICIENT_BALANCE` | 余额不足（常为后端 15）。**禁止同参重试**。引导官网充值 |
| 1 | `RATE_LIMITED` | 短时间提交过多（常为后端 2）。**禁止立即重试**。稍后经用户同意再跑 |
| 1 | `DAILY_LIMIT` | 今日消费已达每日上限（后端 18）。**禁止同参重试**。明日再试或到官网调整限额 |
| 1 | `TASK_FAILED` | 任务失败或开放窗已过（12 +「获取失败」）。**不要**用同一 `--id` 续查；再取数须用户同意后重新创建 |
| 1 | `TIMEOUT` / `NETWORK_ERROR` | 已有信封 `request.id` 时，用同一命令 `--id` 续查，默认最多 1 次；调小了 `--max-wait` 或条数很大时按 [errors.md](references/errors.md) 继续续查。禁止改参重做。Create 尚未返回 id 时不要续查。宿主提前结束进程时不要立刻再跑同一条业务命令 |
| 1 | `HTTP_5xx` / `HTTP_404` / `HTTP_410` / `HTTP_*` | `HTTP_*` 为 `HTTP_<三位状态码>`。`HTTP_5xx` 命令内部已经重试过。传输层 410 与业务码 Gone（TOKEN 停用→`AUTH_ERROR`）不同。如实报告 `message`，不要立刻连打 |
| 1 | `DOCTOR_FAIL` | 读 `metadata.doctor.checks` 定位 Node / TOKEN / HTTPS 失败项；修好后再跑，不要 `--id` 续查 |
| 1 | `API_ERROR` / `UNKNOWN` | 未映射业务码已收成 `API_ERROR`（不再裸透数字）。无包月文案的 14、搜索或热榜解析失败的 13 也是 `API_ERROR`，不要说成套餐超限。转告 `message`，建议联系官网 |

`error_code` 是稳定码或 `HTTP_<三位状态码>`，完整取值见 `assets/output_envelope.schema.json`。查询还在处理、等待预算用尽时是 `TIMEOUT`，不是空结果。`--max-wait` 设得超过开放窗时，可能先收到 `TASK_FAILED`。

## 5. 合规

只处理快手公开数据。调用时会把关键词、链接或热榜类目发到 `www.guaikei.com`（HTTPS）。不上传本地文件，不登录，不发布。不采集私信与非公开联系方式。详见 [SECURITY.md](SECURITY.md)。

结果默认不写文件。需要留底时加 `--save`，或设置 `GUAIKEI_ENABLE_LOG=1`，成功和空结果（`status=empty`）都会写到系统临时目录的 `kuaishou-guaikei/logs/`。POSIX 上权限是仅当前用户可读写；Windows 不使用这组权限位，靠临时目录本身的用户隔离。旧变量 `KS_GUAIKEI_ENABLE_LOG` 已废弃。

开通 token 或人工支持：[快手公开数据技能官网](https://www.guaikei.com)。
