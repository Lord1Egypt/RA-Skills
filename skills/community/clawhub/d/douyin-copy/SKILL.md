---
slug: douyin-copy
name: douyin-copy
displayName: 抖音文案数据｜文案字段·标题内容·文案提取·按需取回
display_name: "抖音文案数据｜文案字段·标题内容·文案提取·按需取回"
display_name_en: "Douyin Copy"
summary: 抖音文案数据所需的公开数据（只读）：关键词搜索按 --keyword 返回作品列表；作品详情 detail-cli 返回标题与 desc 文案字段。输出结构化 JSON，为文案维度整理提供数据源，按需取回、不自动更新。适用于整理作品文案与标题内容。用户/达人搜索不支持粉丝量与认证类型筛选。触发词：抖音文案数据、抖音文案提取、抖音标题查询、douyin copy、douyin caption。
description: 抖音文案数据只读：关键词搜视频/图文、用户/达人搜索、博主作品、作品详情、评论、热榜；可做公域获客/竞品截流（search→comment）与需求挖掘。触发：抖音搜索、搜用户、找达人、找对标账号、获客、线索、截流、高意向、热搜、评论、需求挖掘、痛点、作品详情、博主作品、播放量、选题、舆情、竞品。小红书、快手、B站、微博、公众号不要用本技能。sec_uid、aweme_id、douyin search、douyin user search、douyin hot、douyin detail、douyin comments。
description_zh: "抖音文案数据只读技能：按关键词或链接取回抖音公开作品、评论与博主数据，输出结构化 JSON，不登录不发布，返回接口当次快照。核心是文案维度——关键词搜索按 --keyword 返回作品列表（可 --sort 1 看高赞选题），按视频链接或 aweme_id 用 detail-cli 取标题与 desc 文案字段及播放互动；另有 user-search 按词找达人/对标账号、post-cli 取博主作品、comment-cli 取评论文本、hot-cli 取热榜。适用于整理作品文案与标题内容、选题洞察、对标账号分析、评论观点归纳、需求挖掘与获客（search→comment）。需配置 GUAIKEI_API_TOKEN；包月单次上限视频搜索/作品 30、用户搜索 20、评论 50，超限返回 PLAN_LIMIT（勿同参重试），按量最多 10000 条。仅公开数据，不采私信与非公开联系方式，不自动更新。触发词：抖音文案数据、抖音文案提取、抖音标题查询、douyin copy、douyin caption。"
description_en: "Read-only Douyin copy-data skill: retrieve public videos, comments and creator data as structured JSON by keyword or link, no login or posting; results are a snapshot at query time. Focused on captions and titles: keyword search via --keyword returns a post list (use --sort 1 for top-liked topics), and detail-cli returns title and desc caption fields plus play and engagement counts by video URL or aweme_id; also user-search-cli to find creators or benchmark accounts by keyword, post-cli for a creator posts, comment-cli for comment text, and hot-cli for trending. Use it to organize caption and title content, topic research, benchmark analysis, comment sentiment, demand mining and lead generation (search then comment). Requires GUAIKEI_API_TOKEN. Monthly plan caps: video search/posts 30, user search 20, comments 50; exceeding returns PLAN_LIMIT (do not retry with the same parameters). Up to 10000 items pay-as-you-go. Public data only; no private messages or contacts, no auto-refresh."
license: MIT
version: 1.5.4
author: "新郑市怪奇信息技术工作室"
metadata:
  openclaw:
    primaryEnv: GUAIKEI_API_TOKEN
    requires:
      bins:
        - node
      env:
        - GUAIKEI_API_TOKEN
  tags:
    - "抖音搜索"
    - "抖音用户搜索"
    - "抖音热榜"
    - "抖音评论"
    - "作品详情"
    - "博主作品"
    - "对标账号"
    - "需求挖掘"
    - "公开内容研究"
    - "评论区洞察"
    - "舆情监控"
    - "选题"
    - "douyin"
  examples:
    - '抖音上"AI 教程"最火的视频 → node "<SKILL_ROOT>/src/douyin/search-cli.js" --keyword "AI 教程" --sort 1'
    - '找做 AI 的对标账号 / 搜达人 → node "<SKILL_ROOT>/src/douyin/user-search-cli.js" --keyword "AI" --limit 20'
    - '这个博主最近 30 条作品 → node "<SKILL_ROOT>/src/douyin/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 30'
    - '这条视频的评论区都在说什么 → node "<SKILL_ROOT>/src/douyin/comment-cli.js" --url "https://www.douyin.com/video/xxx" --limit 40'
    - '这条视频的评论里有什么痛点 → 先确认至少取 50 条，同意后 node "<SKILL_ROOT>/src/douyin/comment-cli.js" --url "https://www.douyin.com/video/xxx" --limit 50，再读 references/demand-mining.md'
    - '这条视频多少播放、点赞和文案 → node "<SKILL_ROOT>/src/douyin/detail-cli.js" --url "https://www.douyin.com/video/xxx"'
---

# 🚀 抖音文案数据｜文案字段 · 标题内容 · 文案提取 · 按需取回（无需登录 / 不封号） (Douyin Copy Data)

抖音公开数据只读：关键词搜视频/图文、用户/达人搜索、博主作品、作品详情、评论、热榜；输出结构化 JSON。适用于公开内容研究、选题洞察、对标账号分析、评论区观点归纳、竞品与舆情、热点与需求挖掘。返回的是接口当次快照，时效性以接口为准。**不采集私信、手机号、微信号等非公开联系方式**；结果里没有的字段不要编造。支付与外联边界见 [SECURITY.md](SECURITY.md)。

## 1. ⚠️ 执行前置（每次必过）

1. **用绝对路径执行**：`node "<SKILL_ROOT>/src/douyin/<命令>.js" …`。`<SKILL_ROOT>` = 含本 `SKILL.md` 的那一层真实目录（以当前会话为准；勿套用其它宿主示例路径，勿用 frontmatter `name` 冒充目录名）。已 `cd` 到技能根时可用相对路径 `node src/douyin/…`（见 [faq.md](references/faq.md)）。
2. **确认 `GUAIKEI_API_TOKEN` 已配置**。未配置 → 不执行，走 `AUTH_REQUIRED`（见 §7 / [errors.md](references/errors.md)），禁止先跑「试试看」。
3. **一次只跑一条命令，等进程自己结束**。查询最多约 20 次退避；`--limit` 很大时最长约 22 分钟。**未退出前不要判定失败，不要并发/重复同一命令。**
4. **必填参数不齐先追问**（话术见 [ask.md](references/ask.md)），禁止猜测关键词或链接。
5. **Windows 拼参：cmd 只用双引号**包含空格/中文/URL 的参数；不要用 bash 单引号。引号仍拆坏 → 改用 `--json-args`（[faq.md](references/faq.md)）。Windows / 弱模型优先 `--json-args`。
6. **先校验再跑**：`--dry-run` 只校验参数并打印 `request`（`status=dry_run`），不创建任务、不耗额度；`--version` 打印版本；`--doctor` 检查 Node / TOKEN 格式 / HTTPS 连通（不建任务）。样例信封见 [examples/](examples/)（标注非实时）。

> 开通[抖音文案数据](https://www.guaikei.com) TOKEN， 配 TOKEN / 落盘 / FAQ → [faq.md](references/faq.md)。

## 2. 💎 价值与典型场景（10 秒判断该不该用）

| 你是谁 | 你要做的事 | 用哪个命令 |
| --- | --- | --- |
| 短视频运营 | 找爆款选题、看高赞内容的共同点 | `search-cli.js --sort 1` |
| 运营 / 投放 | 按关键词找对标账号、达人 | `user-search-cli.js` |
| 品牌 / 投放 | 监控已知账号的发文节奏与内容策略 | `post-cli.js` |
| 内容分析 | 看一条视频的文案、播放和互动 | `detail-cli.js` |
| 舆情 / 客服 | 判断一条视频的评论区在骂还是在夸 | `comment-cli.js` |
| 产品 / 运营 | 从评论里看痛点和诉求 | `comment-cli.js`，再读 [demand-mining.md](references/demand-mining.md) |
| 销售 / 增长 | 按关键词在评论区挖高意向线索 | `search`→`comment`，再读 [customer-acquisition.md](references/customer-acquisition.md) |
| 所有人 | 今天抖音在火什么 | `hot-cli.js` |

**典型产出**：结构化 JSON（标题、作者、互动、链接、时间），可导入 Excel/BI 或交给 AI 做选题/竞品/舆情/评论区观点归纳。默认不落盘；需要留底时加 `--save` 或设 `GUAIKEI_ENABLE_LOG=1`（见 [faq.md](references/faq.md)）。

**为什么用它**：无需登录抖音；零第三方依赖；按量单次最多 1 万条；stdout 纯 JSON、日志走 stderr。

> **合规**：调用会把关键词/链接发到 `www.guaikei.com`（HTTPS）。不上传本地文件、不登录抖音、无写操作。仅公开数据，限个人/团队内部分析；不采集私信与非公开联系方式。详见 [SECURITY.md](SECURITY.md)。

## 3. 🎯 识别卡（选命令，命中即停）

执行：`node "<SKILL_ROOT>/src/douyin/<脚本>" …`（下表只写脚本名）。

| 用户要什么 | 命令 | 最少要有 |
| --- | --- | --- |
| 搜视频/图文、爆款、选题 | `search-cli.js` | `--keyword` |
| 搜用户/达人/账号、按词找对标 | `user-search-cli.js` | `--keyword`；可选 `--fans` / `--type` |
| 已知博主的作品、粉丝数据 | `post-cli.js` | 主页链接或 `sec_uid` |
| 某条视频/图文的评论（含痛点） | `comment-cli.js` | 视频链接或 `aweme_id` |
| 某条视频/图文的详情、播放、文案 | `detail-cli.js` | 视频链接或 `aweme_id` |
| 热搜、热榜 | `hot-cli.js` | 可选 `--category`（默认 `default` 热点榜） |

- 痛点 / 需求挖掘：仍用 `comment-cli`；**成功后必须读** [demand-mining.md](references/demand-mining.md)。
- 获客 / 线索 / 截流：`search-cli`（常 `--sort 1`）→ `aweme_id` 跑 `comment-cli`；**成功后必须读** [customer-acquisition.md](references/customer-acquisition.md)。
- 「找客户」与「挖痛点」同时出现：**先追问**要哪一种（[ask.md](references/ask.md)）。

## 4. 🛠️ 命令一行例（详参下沉）

> **详参 / 枚举**：可视化浏览查看 [options.md](references/options.md)；也可参见 [readme.md](readme.md)（含命令参数详表）。**仅在需要确认枚举或拼参时再读，不要每次都读。**
> **Windows**：cmd **只用双引号**；PowerShell 含空格也优先双引号。仍拆坏或弱模型 → `--json-args`。双壳例 → [faq.md](references/faq.md)。

```bash
node "<SKILL_ROOT>/src/douyin/search-cli.js" --keyword "AI 教程" --sort 1 --limit 10
node "<SKILL_ROOT>/src/douyin/user-search-cli.js" --keyword "AI" --limit 20
node "<SKILL_ROOT>/src/douyin/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 30
node "<SKILL_ROOT>/src/douyin/post-cli.js" --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 0
node "<SKILL_ROOT>/src/douyin/comment-cli.js" --url "https://www.douyin.com/video/xxx" --limit 40
node "<SKILL_ROOT>/src/douyin/detail-cli.js" --url "https://www.douyin.com/video/xxx"
node "<SKILL_ROOT>/src/douyin/hot-cli.js"
node "<SKILL_ROOT>/src/douyin/hot-cli.js" --category fun
```

**Windows 双壳（同一条搜索；把 `<SKILL_ROOT>` 换成真实技能根）**：

```bat
REM cmd —— 参数必须用双引号；也可用 --json-args（内层 \"）
node "<SKILL_ROOT>\src\douyin\search-cli.js" --keyword "AI 教程" --sort 1 --limit 10
node "<SKILL_ROOT>\src\douyin\search-cli.js" --json-args "{\"keyword\":\"AI 教程\",\"sort\":1,\"limit\":10}"
```

```powershell
# PowerShell —— 含空格/中文同样用双引号；或改用 --json-args（外单内双）
node "<SKILL_ROOT>/src/douyin/search-cli.js" --keyword "AI 教程" --sort 1 --limit 10
node "<SKILL_ROOT>/src/douyin/search-cli.js" --json-args '{"keyword":"AI 教程","sort":1,"limit":10}'
```

**数量 / 套餐**：未指定 `--limit` 默认 10；不要擅自抓 10000。技能硬上限 10000（按量）。**包月**超限 → `PLAN_LIMIT`：视频搜索/作品 ≤30，用户搜索 ≤20，评论 ≤50；详情与热榜无此条数限制。

口语 → flag 对照 → [routing.md](references/routing.md)。

## 5. 🔀 意图路由（按序命中即停）

```
1. 热榜/热搜/今天什么火 → hot-cli（没说哪一类就用默认热点榜 `default`）
2. 获客+痛点同时出现 → 先追问（ask.md），禁止两边都做
3. 获客/线索/截流/高意向 → search→comment；结束后读 customer-acquisition.md
4. 评论/留言/痛点/需求挖掘 + 有视频 → comment-cli；痛点类结束后读 demand-mining.md
5. 痛点/需求挖掘但无视频链接 → 先追问链接
6. 单条详情/播放/点赞/文案 → detail-cli
7. 搜用户/达人/对标账号（关键词、无主页链接）→ user-search-cli
8. 已有主页/sec_uid 或要某账号作品列表 → post-cli
9. 有关键词且无以上信号 → search-cli
10. 都不明确 → 先追问（ask.md）
```

消歧：单独「视频」不要默认 post/detail。`/user/` → 只能 post；`/video|note/` + 评论 → comment，+ 播放/文案 → detail，都没说 → 追问。「对标」仅关键词 → user-search；已有链接 → post。

## 6. 📜 输出（摘要）

- stdout = 统一 JSON 信封；stderr = 日志。向用户**只摘关键字段**，勿整份粘贴。取数成功/empty 时信封顶层可能有 `cost`（花费估算，见 [contract.md](references/contract.md)）。
- `status=empty` + `NO_MATCH` 退出码 0，**不是失败**。`status=dry_run` + `DRY_RUN_OK` 表示只校验未取数。
- `results`：搜/用户/评论/热榜 = 数组；作品 = `{post,user}`；详情 = 单对象。

完整信封与形态 → [contract.md](references/contract.md)（含上游 Create `id` → `/info` 只传 `id`；CLI schema 不含任务 uuid）。JSON Schema 文件在 `assets/`（入参/出参/信封），清单见 [readme.md](readme.md) 参数章。

## 7. 🚨 错误应对（摘要）

| error_code | 退出码 | Agent |
| --- | --- | --- |
| `AUTH_*` | 3 | **禁止重试**；引导官网检查/开通/续期 TOKEN（含停用 410、未开通 405；勿当成接口下线） |
| `PLAN_LIMIT` | 1 | **禁止同参重试**；降 limit 须用户同意 |
| `INSUFFICIENT_BALANCE` / `DAILY_LIMIT` | 1 | **禁止同参重试**；充值或明日/调限额 |
| `RATE_LIMITED` | 1 | **禁止立即重试** |
| `INVALID_*` | 1/2 | 换词/换链/按 help 改一次；禁止擅自改默认再跑 |
| `NO_MATCH` | 0 | 如实无结果 |
| `TIMEOUT` / `NETWORK_ERROR` | 1 | 同参续等最多 1 次（搜/用户约 9 分钟、作品/详情/评论约 20 分钟复用）；禁止改参「重做」 |

全表 → [errors.md](references/errors.md)。

## 8. 🛑 硬性禁止

- 不得编造数据；不得把空结果说成有结果。
- 不得未征得同意就自动改搜索条件重试。
- `AUTH_*` / `PLAN_LIMIT` / `INSUFFICIENT_BALANCE` / `RATE_LIMITED` / `DAILY_LIMIT` 后不得同参或立即重试。
- 不得把 stderr 原文转述给用户。
- 不得做登录态/私密获取或任何写操作；不得编造手机号/微信号或骚扰脚本。
- 相对路径 `node src/douyin/*.js` 仅在已处于 `<SKILL_ROOT>` 时可用；否则必须用 `node "<SKILL_ROOT>/src/douyin/….js"`。

## 9. 📚 何时读 references（入口总表）

| 时机 | 打开 |
| --- | --- |
| 确认枚举/参数取值 | [options.md](references/options.md) |
| 口语指令 → flag | [routing.md](references/routing.md) |
| 信封 / `results` 形态 | [contract.md](references/contract.md) |
| 完整错误表 | [errors.md](references/errors.md) |
| 缺参追问话术 | [ask.md](references/ask.md) |
| 环境 / FAQ | [faq.md](references/faq.md) |
| 安全与隐私 | [SECURITY.md](SECURITY.md) |
| 样例信封（非实时） | [examples/](examples/) |
| 需求挖掘（取数成功后） | [demand-mining.md](references/demand-mining.md) |
| 公域获客（取数成功后） | [customer-acquisition.md](references/customer-acquisition.md) |
| 版本变更 | [changelog.md](references/changelog.md) |
| 技术人员总览（含命令参数详表 / Schema 清单） | [readme.md](readme.md) |
| 机器可校验 Schema | `assets/*.schema.json` |
