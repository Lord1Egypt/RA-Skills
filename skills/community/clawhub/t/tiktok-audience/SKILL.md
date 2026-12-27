---
slug: tiktok-audience
name: tiktok-audience
displayName: TikTok受众数据｜搜索受众·博主粉丝数·评论者受众·按需取回
display_name: "TikTok受众数据｜搜索受众·粉丝数·评论者受众·按需取回"
display_name_en: "TikTok Audience"
summary: TikTok受众数据所需的公开数据（只读）：关键词搜索按 --keyword 返回视频列表（author_id、author_nickname、author_follower_count，author_follower_count 为博主粉丝数）；博主作品命令按 @用户名 或 sec_uid 取回作品列表；评论返回评论列表（user_nickname、user_sec_uid 等评论者字段）。搜索没有「最新发布」排序。作品列表不含单独的博主信息对象，粉丝数来自搜索结果。输出多语言结构化 JSON，为受众整理提供数据源，按需取回、不自动更新。触发词：TikTok受众数据、TikTok粉丝数、TikTok评论者受众、tiktok audience、tiktok fans。
description: "TikTok受众数据只读技能：关键词搜视频、博主作品、视频评论，输出 JSON，不登录不发布。触发词：TikTok、tiktok、抖音国际版、TikTok搜索、TikTok评论、TikTok博主。用户要查 TikTok 视频、评论、爆款选题、竞品监控、KOL 筛选或评论舆情时使用；抖音、小红书、快手、B站、微博、公众号不要用本技能。"
description_zh: "TikTok受众数据所需的公开数据（只读）：关键词搜索按 --keyword 返回视频列表（author_id、author_nickname、author_follower_count，其中 author_follower_count 为博主粉丝数），支持相关度/最多点赞排序与时间窗筛选；博主作品命令按主页链接、@用户名或 sec_uid 取回博主公开作品列表，支持最新/最热排序；视频评论按链接或作品 ID 返回评论列表（user_nickname、user_sec_uid 等评论者字段）。输出多语言结构化 JSON，stdout 纯 JSON、日志走 stderr，不登录、不发布、不点赞、不评论。搜索没有「最新发布」排序，作品列表不含单独博主信息对象，粉丝数来自搜索结果。按量 Token 单次最多 10000 条；包月搜索/作品 ≤30、评论 ≤40，超限返回 PLAN_LIMIT（退出码 1，勿同参重试）。适用于搜索受众整理、博主粉丝数统计、评论者受众分析与 KOL 筛选。"
description_en: "Read-only TikTok audience data: keyword video search takes --keyword and returns video lists with author_id, author_nickname and author_follower_count (creator follower count), with relevance or most-liked sorting and time-window filters; creator posts retrieves a creator public post list by profile URL, username or sec_uid, with latest or most-liked sorting; video comments returns a comment list by URL or post ID with commenter fields such as user_nickname and user_sec_uid. Output is multilingual structured JSON, pure stdout, logs to stderr. No login, posting, liking or commenting. Search has no latest-publish sort, creator posts lack a separate creator info object, follower counts come from search results. Pay-per-use up to 10000 rows per call; monthly plan limits search and creator posts to 30, comments to 40, returning PLAN_LIMIT when exceeded (exit code 1; no retry). For search audience compilation, creator follower counting, commenter audience analysis and KOL screening."
license: MIT
version: 1.1.6
author: "新郑市怪奇信息技术工作室"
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
    - "TikTok搜索"
    - "TikTok评论"
    - "TikTok博主"
    - "博主作品"
    - "抖音国际版"
    - "爆款选题"
    - "竞品分析"
    - "评论舆情"
    - "公开内容研究"
    - "评论区洞察"
    - "KOL筛选"
    - "tiktok"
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
  examples:
    - "帮我搜 TikTok 上 AI 点赞最多的视频 → node \"<SKILL_ROOT>/scripts/tiktok/search-cli.js\" --keyword \"AI\" --sort 1 --limit 20"
    - "搜日本区的 AI 视频 → node \"<SKILL_ROOT>/scripts/tiktok/search-cli.js\" --keyword \"AI\" --region JP --limit 20"
    - "这个 TikTok 博主最近 30 条作品 → node \"<SKILL_ROOT>/scripts/tiktok/post-cli.js\" --url \"https://www.tiktok.com/@username\" --sort 0 --limit 30"
    - "这条 TikTok 视频评论区在说什么，帮我归纳舆情 → node \"<SKILL_ROOT>/scripts/tiktok/comment-cli.js\" --url \"https://www.tiktok.com/@username/video/1234567890123456789\" --limit 40"
---

# 🎵 TikTok受众数据｜搜索受众 · 博主粉丝数 · 评论者受众 · 按需取回 (TikTok Audience Data)

给一个关键词或一条链接，拿回 TikTok 公开视频和评论。不登录，不发布。结果是一份 JSON。返回的是接口当次快照，时效性以接口为准。**不采集私信、手机号、微信号等非公开联系方式**。外联与落盘边界见 [SECURITY.md](SECURITY.md)。

| 你要做的事 | 用哪个命令 | 你拿到什么 |
| --- | --- | --- |
| 找选题、看高赞 | `search-cli.js` | 视频数组。点赞、播放、评论是数字 |
| 看评论区 | `comment-cli.js` | 评论数组 |
| 看博主作品 | `post-cli.js` | 作品数组。没有单独的粉丝总数对象 |

三个命令成功时 `results` 都是数组。空字符串和数字 0 可能不返回，缺失不一定是没有这个字段。

本技能没有视频详情命令，也不下载视频。视频链接只能拉评论。播放地址可能过期。

## 0. 🧭 每次按这个顺序执行

1. 确认环境变量 `GUAIKEI_API_TOKEN` 已配置。没有配置时直接告诉用户去 [TikTok受众数据](https://www.guaikei.com) 开通，不要先跑一遍试探。
2. **用绝对路径执行**：`node "<SKILL_ROOT>/scripts/tiktok/<命令>.js" …`。`<SKILL_ROOT>` = 含本 `SKILL.md` 的那一层真实目录（以当前会话为准；勿套用其它宿主示例路径，勿用 frontmatter `name` 冒充目录名）。已 `cd` 到技能根时可用相对路径 `node scripts/tiktok/…`（见 [references/faq.md](references/faq.md)）。
3. stderr 出现「处理中」表示任务还在跑。等进程自己退出，再读 stdout 的最后一份 JSON。不要把 stderr 或整份 JSON 念给用户。
4. 按「4. 📦 读结果」的退出码表决定：改参数再试、告诉用户，或停止。
5. **Windows 拼参：cmd 只用双引号**包含空格/中文/URL 的参数；不要用 bash 单引号。引号仍拆坏 → 改用 `--json-args`（[faq.md](references/faq.md)）。Windows / 弱模型优先 `--json-args`。
6. **先校验再跑**：`--dry-run` 只校验参数并打印 `request`（`status=dry_run`），不创建任务；`--version` 打印版本；`--doctor` 检查 Node / TOKEN 格式 / HTTPS（不建任务）。样例见 [examples/](examples/)（非实时）。

查询最多 20 次。间隔从 2 秒起按 2、4、8、16、32 秒增加，之后每次 60 秒，只算等待大约 15 分钟。每次请求本身还有最多 20 秒超时。宿主如果更早结束进程，按超时处理，不要立刻用同一组参数连打。

同一组参数再次执行时，服务端会复用还没过期的任务：搜索大约 9 分钟内，作品和评论大约 20 分钟内，不会另开一条。搜索如果已经等到 `TIMEOUT`，9 分钟的复用窗口通常已经过去，立刻重跑可能新建一条任务。

- 没有关键词或链接就先问，不要编造
- 搜索不传 `--limit` 是 10 条。用户说「全部」再加大，不要自行抓 10000 条。**包月 Token** 搜索/作品勿超 30、评论勿超 40，否则 `PLAN_LIMIT`
- `status=empty` 且退出码 0 是「接口已经完成，没有结果」，不是命令失败
- 搜索若一直处理中直到 `TIMEOUT`，可能是没有可保存的结果。告诉用户换关键词或稍后再试，不要立刻连打

## 1. 🎯 什么时候调用

满足任一条件即调用：用户提到 TikTok、tiktok 或抖音国际版，并要求搜索、看评论、看博主作品或做选题、竞品、舆情。

不要调用：只让写文案；平台是抖音、小红书、快手、B 站、微博、公众号；要求登录、发布、点赞、下载文件或私密数据；没有关键词也没有可识别链接。

## 2. 🔀 路由

按这个顺序判断，命中即停：

1. 要评论、留言、舆情，且对象是一条视频 → `comment-cli.js`
2. 要作品、主页、账号、博主、达人 → `post-cli.js`
3. 有关键词，且没有上面两类信号 → `search-cli.js`
4. 以上都不明确 → 先追问

链接和 id：

- `tiktok.com/@用户名` 只能给 `post-cli.js`。`http`、缺 `www`、`m.tiktok.com` 会在本地改成 `https://www.tiktok.com/@用户名`
- 整段 `MS4w` 开头的 `sec_uid` 只能给 `post-cli.js`。搜索结果用 `author_sec_uid`，或 `author_url`
- `tiktok.com/@用户名/video/数字` 和纯数字 `aweme_id` 只能给 `comment-cli.js`。搜索或作品结果用 `aweme_id`
- `author_id`、`user_id` 是数字 uid，不要交给作品命令
- `vm.tiktok.com`、`vt.tiktok.com`、`tiktok.com/t/` 短链两个命令都不接受。请用户换成标准链接，不要两个命令都试
- `/photo/` 图文链接不支持
- 只拿到一串数字、又没说明是视频 id 还是别的，按评论用；若用户说的是主页，先问

| 用户说 | 应该传 |
| --- | --- |
| 最火、点赞最多、爆款 | `search-cli.js --sort 1` |
| 搜索相关度、默认搜索 | `search-cli.js --sort 0`。搜索没有「按最新发布」 |
| 近一天 | `--time 1` |
| 近一周、这周 | `--time 7` |
| 近一月 / 近三月 / 近半年 | `--time 30` / `90` / `180` |
| 美国区 / 英国 / 日本 / 韩国（搜索） | `--region US` / `GB` / `JP` / `KR`。省略则默认按美国区检索。英国用 `GB` 不是 `UK`（`UK` 会规范成 `GB`） |
| 博主最近发了什么 | `post-cli.js --sort 0 --limit N`。不传 sort 就是最新。没说条数用 10 |
| 这个博主什么最火 | `post-cli.js --sort 1` |
| 评论区 | `comment-cli.js`。没说条数用默认 10 |

搜索的 `--sort 1` 是最多点赞。作品的 `--sort 1` 是最热，`--sort 0` 才是最新。

`--time 2` 不是两天，也不是一周。非法 `--region`（如 `XX`、`EU`）会直接失败。

## 3. 🎛️ 参数

枚举、地区码和数量不在允许范围内时，命令直接失败（退出码 2，`INVALID_ARGS`），不会改成默认值再请求。三个命令都支持 `--help` / `-h`：帮助打在 stderr，退出码 0，stdout 为空。短参数大小写都可以。含空格的关键词用双引号包成一个参数。关键词以 `-` 开头时写成 `--keyword=-AI`，或 `node "<SKILL_ROOT>/scripts/tiktok/search-cli.js" -- -AI`。完整字段见 `assets/*_cli_req.schema.json` 与 [references/options.md](references/options.md)。**Windows**：cmd **只用双引号**；仍拆坏或弱模型 → `--json-args`。双壳例与绝对路径 → [references/faq.md](references/faq.md)。

**Windows 双壳（同一条搜索；把 `<SKILL_ROOT>` 换成真实技能根）**：

```bat
REM cmd —— 不要用单引号
node "<SKILL_ROOT>\scripts\tiktok\search-cli.js" --keyword "AI tutorial" --sort 1 --region JP --limit 20
```

```powershell
# PowerShell
node "<SKILL_ROOT>/scripts/tiktok/search-cli.js" --keyword "AI tutorial" --sort 1 --region JP --limit 20
```

**套餐双上限（重要）**：技能侧硬上限为 10000（按量 Token）。**包月 Token** 超限会返回 `PLAN_LIMIT`（后端 errcode 14），不要当网络错误重试：搜索/作品最多 **30**，评论最多 **40**。具体以官网与本次 `message` 为准。

### 3.1 🔍 关键词搜索

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--keyword` `-k` | 是 | 1–100 个字符，不能是链接，不含 `< > " '` | — |
| `--sort` `-s` | 否 | `0` 相关度 / `1` 最多点赞 | `0` |
| `--time` `-t` | 否 | `0` 全部 / `1` 近 1 日 / `7` 近 7 日 / `30` 近 1 月 / `90` 近 3 月 / `180` 近 6 月 | `0` |
| `--region` `-r` | 否 | ISO 3166-1 alpha-2（如 `US`/`GB`/`JP`/`KR`/`HK`）。省略或空=不传，默认按美国区检索。`UK`→`GB`。非法码失败 | 不传 |
| `--limit` `-l` | 否 | 整数 1–10000（**包月 Token 实际最多 30**） | `10` |

### 3.2 🦸 博主作品

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--url` `-u` | 是 | 主页链接、`@用户名` 或整段 `sec_uid`，最长 255 | — |
| `--sort` `-s` | 否 | `0` 最新 / `1` 最热 | `0` |
| `--limit` `-l` | 否 | 整数 1–10000（**包月最多 30**） | `10` |

### 3.3 💬 视频评论

| 参数 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- |
| `--url` `-u` | 是 | 视频链接或纯数字 `aweme_id`，最长 255 | — |
| `--limit` `-l` | 否 | 整数 1–10000（**包月最多 40**） | `10` |

## 4. 📦 读结果

成功、空结果、失败都是同一份信封。只读 stdout 的最后一份 JSON。`--help` 时 stdout 为空，帮助在 stderr。字段以 `assets/output_envelope.schema.json` 和 `assets/*_cli_resp.schema.json` 为准。取数成功/empty 时信封顶层可能有 `cost`（花费估算：包月为 `1`，按次为条数×单价）；错误响应无此字段。上游 Create `id` → `/info` 只传 `id` 的约定见 [contract.md](references/contract.md)（不影响 CLI 信封）。

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "搜索任务完成",
  "timestamp": "2026/10/26 16:20:00",
  "request": { "command": "search", "keyword": "AI", "sort": 1, "time": 0, "limit": 20 },
  "metadata": { "skill_version": "1.1.6", "runtime_version": "22.22.2", "execution_time": 8421 },
  "results": [{ "aweme_id": "123", "desc": "...", "digg_count": 100 }],
  "cost": 0.08
}
```

空结果仍是退出码 0：`status` 为 `empty`，`error_code` 为 `NO_MATCH`，`results` 为 `null`。失败时 `status` 为 `error`，`results` 为 `null`，`message` 是给人读的原因。

- 搜索、作品、评论成功时 `results` 都是数组
- 搜索作者有三套标识：`aweme_id` 给评论，`author_sec_uid` 或 `author_url` 给作品，`author_id` 是数字 uid
- 评论者同样：`user_sec_uid` 或 `user_url` 给作品，`user_id` 不要交给作品命令
- 作品列表没有粉丝数字段。粉丝在搜索结果的 `author_follower_count`
- 搜索播放地址是字符串 `play_addr`。作品播放地址是字符串数组 `video_url`
- 视频时长用户文档没写单位，按采集端原样的 TikTok 字段理解：视频时长一般为毫秒，音乐时长一般为秒

| 退出码 | error_code | 怎么处理 |
| --- | --- | --- |
| 0 | `OK` / `NO_MATCH` | 没有结果就告诉用户没有匹配内容，不要当成失败重试 |
| 2 | `INVALID_ARGS` / `INVALID_KEYWORD` | 按上一节改参数后再试一次。关键词是链接时改走作品或评论 |
| 1 | `INVALID_URL` | 按路由换命令，或向用户要标准链接。短链不要改命令再试 |
| 3 | `AUTH_REQUIRED` / `AUTH_ERROR` | 停止重试；引导官网检查/开通/续期 TOKEN（含停用业务码 410 Gone、未开通 405；**勿**当成接口下线或任务过期） |
| 1 | `TIMEOUT` | 任务仍在处理，搜索也可能是没有可保存的结果。不要立刻重跑。搜索的复用窗口大约只有 9 分钟，等满超时后再跑可能新建一条任务 |
| 1 | `NETWORK_ERROR` / `HTTP_5xx` / `HTTP_429` / `HTTP_404` / `HTTP_410` | 命令内部已经重试过。传输层 410 与业务码 Gone（TOKEN 停用→`AUTH_ERROR`）不同。退出后再失败就告诉用户稍后再试 |
| 1 | `PLAN_LIMIT` | 套餐单次条数超限（常见于包月）。**禁止同参重试**。转述 `message`；可建议降 `--limit`（搜索/作品≤30，评论≤40）或到官网升级按量；**须用户同意后再跑** |
| 1 | `INSUFFICIENT_BALANCE` | 余额不足（搜索常为后端 16，作品/评论常为 15）。**禁止同参重试**。引导官网充值 |
| 1 | `RATE_LIMITED` | 短时间提交过多（作品/评论常为 2；搜索可能为 1 + 文案）。**禁止立即重试** |
| 1 | `DAILY_LIMIT` | 今日消费已达每日上限（后端 18）。**禁止同参重试**。明日再试或到官网调整限额 |
| 1 | `API_ERROR` / `UNKNOWN` | 未映射业务码已收成 `API_ERROR`（不再裸透数字）。转告 `message`，建议联系官网 |

`error_code` 是字符串。查询还在处理、次数用尽时是 `TIMEOUT`，不是空结果。

## 5. 🔒 合规

只处理 TikTok 公开数据。调用时会把关键词或链接发到 `www.guaikei.com`（HTTPS）。不上传本地文件，不登录，不发布，不下载视频文件。不采集私信与非公开联系方式。详见 [SECURITY.md](SECURITY.md)。

成功结果默认不写文件。需要留底时加 `--save`，或设置 `GUAIKEI_ENABLE_LOG=1`，文件写到系统临时目录的 `tiktok-guaikei/logs/`。POSIX 上权限是仅当前用户可读写；Windows 不使用这组权限位，靠临时目录本身的用户隔离。旧变量 `TT_GUAIKEI_ENABLE_LOG` 已废弃。

开通 token 或更多帮助：[TikTok受众数据](https://www.guaikei.com)。
