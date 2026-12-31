---
name: weibo-analysis
description: 微博公开数据只读：热搜榜、关键词搜索、博主主页微博与资料、单条微博评论；适合公开内容研究、选题洞察、舆情与话题观察。返回接口当次快照，时效性以接口为准。不采集私信、手机号、微信号等非公开联系方式。触发：微博热搜、微博搜索、搜微博、博主微博、微博主页、微博评论、微博舆情、微博话题。抖音、小红书、快手、B站、公众号不要用本技能。weibo hot、weibo search、weibo post、weibo comment。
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
  tags:
    - "微博热搜"
    - "微博搜索"
    - "博主微博"
    - "微博评论"
    - "舆情"
    - "weibo"
  examples:
    - '今天微博在聊什么 → node "<SKILL_ROOT>/scripts/weibo/hot-cli.js"'
    - '文娱热搜 → node "<SKILL_ROOT>/scripts/weibo/hot-cli.js" --category fun'
    - '搜「AI 教程」的实时微博 → node "<SKILL_ROOT>/scripts/weibo/search-cli.js" --keyword "AI 教程" --search-type 2'
    - '这个博主最近发了什么 → node "<SKILL_ROOT>/scripts/weibo/post-cli.js" --url "6105713761" --limit 20'
    - '这条微博的评论 → node "<SKILL_ROOT>/scripts/weibo/comment-cli.js" --url "https://weibo.com/detail/123" --limit 20'
---

# 微博数据助手 | 微博热搜、搜索、博主微博与评论 (Weibo)

微博公开数据只读：热搜榜、关键词搜索、博主主页微博与资料、单条微博评论。输出结构化 JSON。返回的是接口当次快照，时效性以接口为准。**不采集私信、手机号、微信号等非公开联系方式**。外联与落盘边界见 [SECURITY.md](SECURITY.md)。

## 1. 执行前置（每次必过）

1. **用绝对路径执行**：`node "<SKILL_ROOT>/scripts/weibo/<命令>.js" …`。`<SKILL_ROOT>` = 含本 `SKILL.md` 的那一层真实目录。已 `cd` 到技能根时可用相对路径 `node scripts/weibo/…`。
2. **确认 `GUAIKEI_API_TOKEN` 已配置**。未配置 → 不执行，走 `AUTH_REQUIRED`，禁止先跑「试试看」。
3. **一次只跑一条命令，等进程自己结束**。单次命令默认最多等 120 秒，可用 `--max-wait <秒>` 调整（10–900）。首次创建任务的请求最多会占用 20 秒，`--max-wait` 小于 20 且网络卡住时，总耗时可能到约 20 秒。宿主命令超时更短时，把 `--max-wait` 设得比它至少小 10 秒，并保证宿主超时不少于 30 秒。默认条数任务的后端开放窗约 4 分钟，过期后 `/info` 可能直接回失败。**未退出前不要判定失败，不要并发/重复同一命令。** `TIMEOUT` / `NETWORK_ERROR` 或 `TASK_FAILED` 时用信封里的 `request.id` 执行同一命令 `--id <uuid>` 续查，不要再带原业务参数。仍「获取失败」就稍后再用同一 `--id`，不要同参重新创建。
4. **必填参数不齐先追问**（话术见 [ask.md](references/ask.md)），禁止猜测关键词或链接。
5. **Windows 拼参：cmd 只用双引号**包含空格/中文/URL 的参数。引号仍拆坏 → 改用 `--json-args`。
6. **先校验再跑**：`--dry-run` 只校验参数并打印 `request`（`status=dry_run`），不创建任务；`--id` 的 dry-run 只校验 uuid。`--version` 打印纯文本版本；`--help` 打印帮助。`--doctor` 检查 Node / TOKEN 格式 / 对应查询接口 HTTPS（GET，HTTP 2xx/3xx 才通过；不建任务），stdout 仍是统一信封：通过为 `status=success` + `OK`，未通过为 `status=error` + `DOCTOR_FAIL`；检查详情在 `metadata.doctor`，`results` 为 `null`。`--doctor` 只在首次接入或排查环境时用，不必每次执行；通过只说明本地环境就绪，**不代表** TOKEN 有效、余额充足或已开通该接口。样例见 [examples/](examples/)（非实时）。

> 开通微博接口 TOKEN、配 TOKEN / 落盘 / FAQ → [faq.md](references/faq.md)。

## 2. 价值与典型场景

| 你是谁 | 你要做的事 | 用哪个命令 |
| --- | --- | --- |
| 所有人 | 看当下微博在聊什么 | `hot-cli.js` |
| 运营 / 舆情 | 按关键词找微博、话题、账号 | `search-cli.js` |
| 运营 / 舆情 | 看某博主主页资料或已发微博 | `post-cli.js` |
| 舆情 / 客服 | 看一条微博下面在说什么 | `comment-cli.js` |

**典型产出**：结构化 JSON（热搜标题与热度；微博正文、作者、互动、链接；博主粉丝/简介或主页微博列表；评论文本、点赞、用户）。默认不落盘；需要留底时加 `--save` 或设 `GUAIKEI_ENABLE_LOG=1`。

**为什么用它**：无需登录微博；零第三方依赖；stdout 纯 JSON、日志走 stderr。

> **合规**：调用会把关键词/链接发到 `www.guaikei.com`（HTTPS）。不上传本地文件、不登录微博、无写操作。仅公开数据，限个人/团队内部分析；不采集私信与非公开联系方式。详见 [SECURITY.md](SECURITY.md)。

## 3. 识别卡（选命令，命中即停）

执行：`node "<SKILL_ROOT>/scripts/weibo/<脚本>" …`。

| 用户要什么 | 命令 | 最少要有 |
| --- | --- | --- |
| 热搜、热榜、今天什么火 | `hot-cli.js` | 无（默认实时热搜）；续查用 `--id` |
| 搜微博、话题、用户、视频 | `search-cli.js` | `--keyword`；续查用 `--id` |
| 某博主主页资料 / 已发微博 | `post-cli.js` | 数字 UID 或主页链接；续查用 `--id` |
| 某条微博的评论 | `comment-cli.js` | 正文链接、`t.cn` 短链或数字 mid；续查用 `--id` |

## 4. 命令一行例

> 枚举见 [options.md](references/options.md)。**仅在需要确认取值时再读。**

```bash
node "<SKILL_ROOT>/scripts/weibo/hot-cli.js"
node "<SKILL_ROOT>/scripts/weibo/hot-cli.js" --category fun
node "<SKILL_ROOT>/scripts/weibo/search-cli.js" --keyword "AI 教程" --search-type 1 --limit 10
node "<SKILL_ROOT>/scripts/weibo/post-cli.js" --url "6105713761" --limit 20
node "<SKILL_ROOT>/scripts/weibo/post-cli.js" --url "https://weibo.com/u/6105713761" --limit 0
node "<SKILL_ROOT>/scripts/weibo/comment-cli.js" --url "https://weibo.com/detail/123" --sort 0 --limit 20
node "<SKILL_ROOT>/scripts/weibo/comment-cli.js" --url "5369045752217697"
node "<SKILL_ROOT>/scripts/weibo/search-cli.js" --id 123e4567-e89b-42d3-a456-426614174000
```

**Windows 双壳（把 `<SKILL_ROOT>` 换成真实技能根）**：

```bat
node "<SKILL_ROOT>\scripts\weibo\search-cli.js" --keyword "AI 教程" --search-type 2 --limit 10
node "<SKILL_ROOT>\scripts\weibo\search-cli.js" --json-args "{\"keyword\":\"AI 教程\",\"search_type\":2,\"limit\":10}"
```

```powershell
node "<SKILL_ROOT>/scripts/weibo/search-cli.js" --keyword "AI 教程" --search-type 2 --limit 10
node "<SKILL_ROOT>/scripts/weibo/search-cli.js" --json-args '{"keyword":"AI 教程","search_type":2,"limit":10}'
```

**数量 / 套餐**：未指定 `--limit` 默认 10（`post` 的 `0` 表示只要博主资料）。不要擅自抓 10000。技能硬上限 10000（按量）。**包月**超限 → `PLAN_LIMIT`：搜索 / 博主微博 ≤30，评论 ≤50。热搜按次，没有条数上限。

口语 → flag 对照 → [routing.md](references/routing.md)。

## 5. 意图路由（按序命中即停）

```
1. 热榜/热搜/今天什么火 → hot-cli（没说哪一类就用默认实时热搜）
2. 评论/留言 + 有正文链接、t.cn 短链或数字 mid → comment-cli
3. 评论但没有链接或 mid → 先追问
4. 博主主页 / TA 发了什么 / 粉丝数 + 有 UID 或主页链接 → post-cli
5. 要拉博主微博但没有 UID/主页 → 先追问
6. 有关键词且无以上信号 → search-cli（没说类型就用综合 1）
7. 都不明确 → 先追问（ask.md）
```

消歧：单条正文链接、`https://t.cn/*`、数字 mid 走 comment。数字 UID、`weibo.com/u/{uid}`、`m.weibo.cn/u/{uid}`、`weibo.com/{uid}` 走 post。花名主页不支持。按关键词找人仍是 search `--search-type 3`。

## 6. 输出（摘要）

- stdout = 统一 JSON 信封；stderr = 日志。只解析 stdout，不要用 `2>&1` 合并两路输出。向用户**只摘关键字段**，勿整份粘贴。取数成功或 empty 时信封顶层可能有 `cost`。
- `status=empty` + `NO_MATCH` 退出码 0，**不是失败**。`status=dry_run` + `DRY_RUN_OK` 表示只校验未取数。`--doctor` 通过为 `success` + `OK`，未通过为 `error` + `DOCTOR_FAIL`；详情看 `metadata.doctor`。
- `results`：热搜 / 搜索 / 评论多为数组；`post` 为对象（`post` 列表和/或 `user` 资料）。热搜：排名、标题、热度。搜索：正文、作者、互动、链接。博主微博：正文、互动、链接，或粉丝/简介。评论：文本、点赞、时间、用户。
- Create 成功后信封 `request.id` 为任务 uuid。`TIMEOUT` / 失败 / 空结果在已拿到 id 时同样带回。
- 续查：同一命令只传 `--id <uuid>`（可加 `--max-wait` / `--save` / `--dry-run`），不要与 `--keyword` / `--url` / `--category` 混用。续查返回的 `request` 只有 `command` 和 `id`，原业务参数看首次调用的信封。

完整信封 → [contract.md](references/contract.md)。查询只接受任务 id。按 id 取数不走 60 分钟完成态窗。

## 7. 错误应对（摘要）

| error_code | 退出码 | Agent |
| --- | --- | --- |
| `AUTH_*` | 3 | **禁止重试**；引导官网检查/开通/续期 TOKEN |
| `PLAN_LIMIT` | 1 | **禁止同参重试**；降 limit 须用户同意 |
| `INSUFFICIENT_BALANCE` / `DAILY_LIMIT` | 1 | **禁止同参重试**；充值或明日/调限额 |
| `RATE_LIMITED` | 1 | **禁止立即重试** |
| `INVALID_*` | 1/2 | 换词/换链/换正确 `--id`/按 help 改一次；禁止擅自改默认再跑。坏任务 id（12 +「任务id错误」）也走这里 |
| `NO_MATCH` | 0 | 如实无结果 |
| `TASK_FAILED` | 1 | 任务失败或开放窗已过（12 +「获取失败」）。用信封 `request.id` 执行同一命令 `--id` 续查；仍失败则稍后再用同一 `--id`。不要同参重新创建 |
| `TIMEOUT` / `NETWORK_ERROR` | 1 | 用 `request.id` 执行 `--id` 续查，默认最多 1 次；调小了 `--max-wait` 或条数很大时按 [errors.md](references/errors.md) 继续续查。禁止改参「重做」。Get by id 不走 60 分钟取数窗 |
| `HTTP_*` / `UNKNOWN` | 1 | 如实报告 `message`，不反复重试 |
| `DOCTOR_FAIL` | 1 | 读 `metadata.doctor.checks` 定位 Node / TOKEN / HTTPS 失败项；修好后再跑，不要 `--id` 续查 |

全表 → [errors.md](references/errors.md)。

## 8. 硬性禁止

- 不得编造数据；不得把空结果说成有结果。
- 不得未征得同意就自动改搜索条件重试。
- `AUTH_*` / `PLAN_LIMIT` / `INSUFFICIENT_BALANCE` / `RATE_LIMITED` / `DAILY_LIMIT` 后不得同参或立即重试。
- 不得把 stderr 原文转述给用户。
- 不得做登录态/私密获取或任何写操作；不得编造手机号/微信号或骚扰脚本。
- 相对路径仅在已处于 `<SKILL_ROOT>` 时可用。

## 9. 何时读 references

| 时机 | 打开 |
| --- | --- |
| 确认枚举/参数取值 | [options.md](references/options.md) |
| 口语指令 → flag | [routing.md](references/routing.md) |
| 信封 / `results` 形态 | [contract.md](references/contract.md) |
| 完整错误表 | [errors.md](references/errors.md) |
| 缺参追问话术 | [ask.md](references/ask.md) |
| 环境 / FAQ | [faq.md](references/faq.md) |
| 安全与隐私 | [SECURITY.md](SECURITY.md) |
| 版本变更 | [changelog.md](references/changelog.md) |
| 技术人员总览 | [readme.md](readme.md) |
