# 🚀 公域流量精准获客与竞品截流系统 | 关键词搜索 · 用户搜索 · 博主作品 · 作品详情 · 视频评论 · 热榜（无需登录 / 不封号）

> **💡一句话价值**：一条命令拿到抖音公开的视频/用户/作者/作品详情/评论/热榜数据，直接输出结构化 JSON——做爆款选题、找对标账号、公开内容研究、账号监控、单条作品数据和热点追踪，不用再手动刷抖音。返回的是接口当次快照，时效性以接口为准。

**一句话简介**：抖音公开数据只读技能，支持关键词搜索视频与图文、用户/达人搜索、博主作品与粉丝数据、单条作品详情、视频图文评论、热榜快照；适合公开内容研究、选题洞察、对标账号分析、评论区观点归纳与需求挖掘，并可按剧本做公域获客（search→comment）。全部以结构化 JSON 输出，不登录、不发布、不点赞、不评论。**不采集私信、手机号、微信号等非公开联系方式。** 关键词：抖音搜索、抖音用户搜索、抖音热搜、抖音热榜、抖音评论、需求挖掘、痛点、播放量、作品详情、博主作品、对标账号、竞品分析、选题挖掘、舆情监控、公开内容研究、评论区洞察、douyin search、douyin user search、douyin hot、douyin detail、douyin comments。

**维护状态**：持续更新中，当前版本 `2.0.0`，[更新日志](references/changelog.md)。Agent 执行卡见 [SKILL.md](SKILL.md)。安全与隐私见 [SECURITY.md](SECURITY.md)。发布前跑 `npm run check`；无 TOKEN 时可先 `--dry-run`，样例见 [examples/](examples/)。

> **🔥核心优势**
>
> - 安全：无需登录你的抖音账号，不存在风控 / 封号问题；只读公开数据，不采集非公开联系方式
> - 强大：按量 Token 单次最多 10000 条；包月 Token 视频搜索/作品最多 30、用户搜索最多 20、评论最多 50
> - 全面：出参覆盖作者、互动（点赞/评论/收藏/分享/推荐）、标签、链接、音乐、话题等可用字段
> - 灵活：支持排序（综合/最多点赞/最新）、时间（1天/7天/半年）、时长、内容类型（视频/图文）多维度筛选
> - 轻量：零第三方 npm 依赖，Node.js 内置模块直接跑，无需部署服务；取数需官网 TOKEN
> - 友好：stdout 纯 JSON、日志走 stderr，AI 可直接解析；可选 `--save` / `GUAIKEI_ENABLE_LOG=1` 落盘便于二次分析

## ✅ 我能帮你解决什么（10 秒判断）

| 你是谁     | 你要做的事                       | 用哪个功能                  |
| ---------- | -------------------------------- | --------------------------- |
| 短视频运营 | 找爆款选题、分析高赞视频规律     | 关键词搜索（点赞/最新排序） |
| 短视频运营 | 找低粉爆款素人及其作品           | 搜索→互动初筛→博主粉丝 + [低粉爆款剧本](references/low-follower-viral.md) |
| 运营/投放  | 按关键词找对标账号、达人         | 用户搜索                    |
| 销售/增长  | 评论区挖高意向线索、竞品截流     | 搜索→评论 + [获客剧本](references/customer-acquisition.md) |
| 品牌/投放  | 监控已知账号的内容策略和发文节奏 | 博主作品抓取                |
| 内容分析   | 看一条视频的文案、播放和互动     | 作品详情                    |
| 舆情/客服  | 看一条视频评论区在骂还是在夸     | 评论抓取                    |
| 内容策划   | 快速追热点、找当天的流量入口     | 热榜（类目可选，当次快照）   |
| 数据分析   | 把抖音数据导入 Excel/BI 做周报   | 结构化 JSON + 可选日志落盘  |

**典型产出**：结构化 JSON（含标题、作者、点赞/评论/收藏/分享、标签、视频链接、发布时间），可直接导入 Excel / BI，或交给 AI 生成**选题库、竞品对比表、舆情周报、发文节奏分析、公域线索表、低粉爆款名单**。剧本见 [需求挖掘](references/demand-mining.md)、[公域获客](references/customer-acquisition.md)、[低粉爆款](references/low-follower-viral.md)。

---

## 🚀 3 步接入

1. **装 Node.js**（16.14.0+，Windows/Mac/Linux 均可，约 2 分钟）
2. **拿 TOKEN**：访问 [抖音搜索技能官网](https://www.guaikei.com) 自助开通，配置环境变量 `GUAIKEI_API_TOKEN`
   - Windows cmd：`set GUAIKEI_API_TOKEN=你的TOKEN`
   - Windows PowerShell：`$env:GUAIKEI_API_TOKEN="你的TOKEN"`
   - Linux/MacOS：`export GUAIKEI_API_TOKEN=你的TOKEN`
3. **进入技能目录，先自检再执行一条命令**：
   ```bash
   cd <本技能所在目录>   # 即 readme.md / SKILL.md 所在的那一层
   # 检查环境，不计费；只校验 TOKEN 格式，不验证有效性和余额
   node scripts/douyin/hot-cli.js --doctor
   # 校验参数，不计费
   node scripts/douyin/hot-cli.js --dry-run
   # 正式取数，热榜按次计费
   node scripts/douyin/hot-cli.js
   ```

> ⚠️ 一次只跑一条命令，跑完等进程自己退出。小查询常常十几秒；单次命令默认最多等 120 秒，可用 `--max-wait` 调整。`TIMEOUT` / `NETWORK_ERROR` 时用信封 `request.id` 执行 `--id` 续查。**进程未退出前不要重复发起同一条命令**。

---

### 最快上手（复制就能跑）

以下命令都会正式取数并计费；示例条数在包月上限内。只想核对参数时，在命令末尾加 `--dry-run`。

```bash
# 🔎 搜"AI"相关的抖音视频
node scripts/douyin/search-cli.js --keyword "AI"

# 🔎 按点赞排序找爆款（最常用）
node scripts/douyin/search-cli.js --keyword "AI" --sort 1

# 🔎 近 7 天"AI 模型"的最新 20 条
node scripts/douyin/search-cli.js --keyword "AI 模型" --sort 2 --time 7 --limit 20

# 👤 按关键词找用户 / 对标账号
node scripts/douyin/user-search-cli.js --keyword "AI" --limit 20

# 🦸 抓某个博主的作品（直接粘贴 App 分享链接也行）
node scripts/douyin/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 20

# 🦸 只要博主的粉丝数 / 获赞数等互动数据
node scripts/douyin/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 0

# 💬 看这条视频的评论
node scripts/douyin/comment-cli.js --url "https://www.douyin.com/video/xxx" --limit 40

# 📄 看这条视频的详情（文案、播放、点赞、作者）
node scripts/douyin/detail-cli.js --url "https://www.douyin.com/video/xxx"

# 📡 抖音热榜（默认热点榜；可选 --category）
node scripts/douyin/hot-cli.js
node scripts/douyin/hot-cli.js --category seeding
```

> 💡 **Windows**：cmd **只用双引号**包参数（勿用单引号）；PowerShell 含空格/中文也优先双引号。双壳示例与拆参排障见 [references/faq.md](references/faq.md)。
> 💡 支持直接粘贴 App 分享文案（含"复制到剪贴板…"字样和短链），链接会自动抽取、参数自动清理。

---

### 你会得到什么（真实输出结构示例）

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "搜索任务完成",
  "timestamp": "2026/9/4 20:13:20",
  "request": {
    "command": "search",
    "keyword_raw": "AI 教程",
    "keyword": "AI 教程",
    "sort": 1,
    "time": 0,
    "duration": 0,
    "content": 0,
    "limit": 20,
    "id": "123e4567-e89b-42d3-a456-426614174000"
  },
  "metadata": {
    "skill_version": "2.0.0",
    "runtime_version": "22.x",
    "execution_time": 34210
  },
  "results": [
    {
      "aweme_id": "7625...",
      "desc": "3 分钟讲透 RAG…",
      "author_nickname": "某某说AI",
      "author_sec_uid": "MS4wLjABAAAA…",
      "author_url": "https://www.douyin.com/user/MS4wLjABAAAA…",
      "digg_count": 13324,
      "comment_count": 118,
      "share_count": 2861,
      "collect_count": 11486,
      "url": "https://www.douyin.com/video/7625...",
      "create_time": 1775434101,
      "create_time_str": "2026/4/5 10:08:21",
      "tags": ["#AI", "#教程"]
    }
  ],
  "cost": 0.08
}
```

- 可选顶层 `cost`：取数成功/empty 时的花费**估算**（包月为 `1`；按次按条数×单价；热榜按次）；错误通常无此字段。详见 [references/contract.md](references/contract.md)。
- 视频搜索、用户搜索、评论、热榜成功时 `results` 是**数组**；博主作品成功时 `results` 是**对象**，包含 `post`（作品数组）和 `user`（博主信息）。
- 空结果是 `"status": "empty"` + `error_code: "NO_MATCH"`，**退出码仍然是 0，属正常情况，不是失败**。
- 字段较多（含封面图、播放地址等长 URL），向用户汇报时建议只摘取 `desc` / `author_nickname` / `digg_count` / `url` / `create_time_str` 等关键字段。

---

## 📌 适用场景（我该不该用？）

- 需要短视频选题 → 关键词搜索 + 点赞排序（`--sort 1`）
- 需要按词找对标账号 / 达人 → 用户搜索（`user-search-cli.js`）
- 需要研究已知账号 → 按主页链接抓取其公开作品（**一次抓一个账号**，多个账号逐条执行）
- 需要看账号体量 → 作品命令加 `--limit 0`，直接拿粉丝数 / 获赞数
- 需要分析内容舆情 → 获取视频/图文评论，可做观点聚类
- 需要快速追热点 → 热榜当次快照（`--category` 可选；含排名、热度、角标等）
- 需要做营销报告 → 输出结构化 JSON；需要留底时加 `--save` 或设 `GUAIKEI_ENABLE_LOG=1`

## 🔍 和其他方式比，凭什么用它？

| 对比项         | 本技能                     | 手动刷抖音            | 自己写爬虫                   |
| -------------- | -------------------------- | --------------------- | ---------------------------- |
| 上手成本       | 一条命令，5 分钟接入       | 0，但整理数据极费时间 | 需要逆向/维护，门槛高        |
| 登录与封号风险 | **无需登录，只读公开数据** | 无                    | 高（需带登录态，易触发风控） |
| 数据结构       | 标准 JSON，字段齐全        | 手抄                  | 自己定义                     |
| 单次规模       | 按量最多 10000；包月满足基本使用   | 受限于人肉            | 受限于风控                   |
| 维护成本       | 平台负责更新               | 无                    | 接口一变就失效               |
| 配合 AI 分析   | 天然适配（stdout 纯 JSON） | 不适配                | 需额外处理                   |

---

## 🔧 命令与参数详表

> 口语化指令枚举续读 [references/options.md](references/options.md)。机器 Schema 见 `assets/`。信封与 `results` 形态见 [references/contract.md](references/contract.md)。

### 关键词搜索 `search-cli.js`

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--keyword` | `-k` | ✅ | 2–50 个字符，不能是链接，不含 `< > " ' &` | — |
| `--sort` | `-s` | | 0 综合 / 1 最多点赞 / 2 最新发布 | 0 |
| `--time` | `-t` | | 0 全部 / 1 一天内 / 7 七天内 / 180 半年内 | 0 |
| `--duration` | `-d` | | 0 不限 / 1 1分钟以下 / 2 1-5分钟 / 3 5分钟以上 | 0 |
| `--content` | `-c` | | 0 不限 / 1 视频 / 2 图文 | 0 |
| `--limit` | `-l` | | 1–10000（**包月 Token 实际最多 30**） | 10 |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

未指定 `--limit` 时只返回 10 条。用户说「全部」再显式加大，不要自作主张抓 10000。关键词以 `-` 开头时写成 `--keyword=-AI`，或 `node scripts/douyin/search-cli.js --dry-run -- -AI`。`--` 表示后面全是位置参数，不能再跟 `--dry-run` / `--save` 等选项。

**套餐双上限**：技能硬上限 10000（按量）。**包月**超限返回 `PLAN_LIMIT`：视频搜索/作品最多 **30**，用户搜索最多 **20**，评论最多 **50**；详情与热榜无条数上限（热榜按次）。

### 用户搜索 `user-search-cli.js`

按关键词搜用户/达人/账号。成功时 `results` 是**用户数组**（含 `sec_uid`、`uid`、`unique_id`、`nickname`、`fans`、`like`、`publish_cnt`，以及认证/直播相关字段 `verification_type`、`enterprise_verify_reason`、`custom_verify`、`live_status`、`room_id` 等；有 `sec_uid` 时含 `author_url`）。**不是**视频搜索。可选 `--fans` / `--type` 筛选。入参见 [user_search_cli_req.schema.json](assets/user_search_cli_req.schema.json)，出参见 [user_search_cli_resp.schema.json](assets/user_search_cli_resp.schema.json)。

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--keyword` | `-k` | ✅ | 2–50 个字符，不能是链接，不含 `< > " ' &` | — |
| `--fans` | | | 0 不限；1=1000以下；2=1000-1w；3=1w-10w；4=10w-100w；5=100w以上 | 0 |
| `--type` | | | 0 不限；1 普通用户；2 企业认证；3 个人认证 | 0 |
| `--limit` | `-l` | | 1–10000（**包月最多 20**） | 10 |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

找到账号后要看作品，用 `author_url` 或 `sec_uid` 再跑 `post-cli.js`。

### 博主作品 `post-cli.js`

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | `-u` | ✅ | `douyin.com/user/xxx`、`v.douyin.com/xxx`，或 `sec_uid`（`MS4wLjA` 开头） | — |
| `--limit` | `-l` | | 0–10000（**包月最多 30**；**`0` = 只取博主互动数据**） | 10 |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

成功时 `results` 是**对象**，含 `post`（作品数组）和 `user`（博主信息）。

### 视频评论 `comment-cli.js`

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | `-u` | ✅ | `douyin.com/video/xxx`、`douyin.com/note/xxx`、`v.douyin.com/xxx`，或纯数字 `aweme_id` | — |
| `--limit` | `-l` | | 1–10000（**包月最多 50**） | 10 |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

### 作品详情 `detail-cli.js`

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--url` | `-u` | ✅ | `douyin.com/video/xxx`、`douyin.com/note/xxx`、`v.douyin.com/xxx`，或纯数字 `aweme_id` | — |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

没有 `--limit`。成功时 `results` 是**一条作品对象**，不是数组，也不含评论。图文（note）通常没有播放数和时长。

### 热榜 `hot-cli.js`

| 参数 | 缩写 | 必填 | 取值 | 默认 |
| --- | --- | --- | --- | --- |
| `--category` | `-c` | | `default` 热点；`seeding` 种草；`fun` 娱乐；`social` 社会；`challenge` 挑战 | default |
| `--id` | | | 续查任务 uuid；可单独出现 | — |

异步任务：创建后轮询。成功时 `results` 为数组（`word` / `position` / `hot_value` 等，多为字符串）。显式非法类目 → `INVALID_ARGS`。支持 `--save`。

### 共用参数

`--id` 续查、`--max-wait` 等待上限、`--save` 落盘、`--dry-run` 校验、`--json-args` 传参，六个命令都支持，见 [references/options.md](references/options.md)。

### Schema 入口

- 上游 Create/`id` 与 CLI `--id` 续查约定 → [references/contract.md](references/contract.md)
- 输出信封 [output_envelope.schema.json](assets/output_envelope.schema.json)
- 关键词搜索 [入参](assets/search_cli_req.schema.json) / [出参](assets/search_cli_resp.schema.json)
- 用户搜索 [入参](assets/user_search_cli_req.schema.json) / [出参](assets/user_search_cli_resp.schema.json)
- 博主作品 [入参](assets/post_cli_req.schema.json) / [出参](assets/post_cli_resp.schema.json)
- 评论 [入参](assets/comment_cli_req.schema.json) / [出参](assets/comment_cli_resp.schema.json)
- 作品详情 [入参](assets/detail_cli_req.schema.json) / [出参](assets/detail_cli_resp.schema.json)
- 热榜 [入参](assets/hot_cli_req.schema.json) / [出参](assets/hot_cli_resp.schema.json)

口语 → 命令对照：[references/routing.md](references/routing.md)。错误全表：[references/errors.md](references/errors.md)。

---

## ⚠️ 重要限制（不踩坑）

- 仅抓取抖音**公开**数据，不支持私密/隐藏内容；不采集私信、手机号、微信号等非公开联系方式
- 返回为接口**当次快照**，时效性以接口为准（含热榜）
- 需要配置 `GUAIKEI_API_TOKEN` 才能运行；调用会把关键词/链接发送至第三方 API（www.guaikei.com，HTTPS）
- 数据仅限个人/团队内部使用，禁止违规分发
- 小查询常常十几秒内结束，条数越大越慢。进程会自己创建任务并按 `id` 继续查询，单次命令默认最多等 120 秒（`--max-wait` 可设 10–900 秒），到时返回 `TIMEOUT` 与任务 id。默认条数任务的后端开放窗约 4 分钟，过期后返回 `TASK_FAILED`
- 播放地址和分享链接有时效，过期后需要重新获取
- 安全与隐私细节见 [SECURITY.md](SECURITY.md)

---

## ❓ 常见问题（秒解决）

> **Q：运行报错，提示无权限 / 退出码 3？**
>
> A：`GUAIKEI_API_TOKEN` 未配置、格式无效或已过期。令牌须为 16-256 位字母、数字、下划线或连字符。配置方式见上文"3 步接入"。请注意保密，不要泄露给他人。

> **Q：搜索结果为空？**
>
> A：换常用关键词，或把 `--time` 改为 0（全部时间）。空结果退出码为 0，属正常情况。

> **Q：提示 `Cannot find module`？**
>
> A：没有先进入技能目录。先 `cd` 到 `SKILL.md` / `readme.md` 所在目录，再执行 `node scripts/douyin/...`。

> **Q：输出文件在哪里？**
>
> A：默认**不**写文件。需要留底时加 `--save`，或设置环境变量 `GUAIKEI_ENABLE_LOG=1`。成功和空结果（`status=empty`）都会写入，stderr 会打印路径，目录为系统临时目录下的 `douyin-guaikei/logs/当天日期/`（Windows 多为 `%TEMP%`）。文件名带 `${pid}_` 前缀，例如：
>
> - 搜索：`${pid}_时间戳_关键词_排序_时间_时长_类型_search.json`
> - 用户搜索：`${pid}_时间戳_关键词_数量_user_search.json`
> - 博主作品：`${pid}_时间戳_博主sec_uid或短链码_post.json`
> - 评论：`${pid}_时间戳_视频aweme_id或短链码_comment.json`
> - 详情：`${pid}_时间戳_视频aweme_id或短链码_detail.json`
>
> 旧版曾写入技能目录 `logs/`，现已不再写入，可自行删除。

> **Q：支持哪些链接形式？**
>
> A：PC 链接（`douyin.com/user/xxx`、`douyin.com/video/xxx`、`douyin.com/note/xxx`）、App 短链（`v.douyin.com/xxx`）、`iesdouyin.com` 分享链接、sec_uid、aweme_id。链接里的 `?from_tab_name=` 等参数会自动剥离，直接粘贴整段分享文案也可以。

> **Q：单次最多多少条？调用失败扣不扣量？**
>
> A：技能侧硬上限 10000 条/次（按量 Token）。**包月 Token** 视频搜索/作品最多 30、用户搜索最多 20、评论最多 50，超限返回 `PLAN_LIMIT`（退出码 1），不要当网络错误重试。具体计费口径以官网说明为准。

> **Q：报错 `PLAN_LIMIT` / 提示包月受限？**
>
> A：当前套餐单次条数不够。降低 `--limit` 后经用户同意再跑，或到 [抖音竞品分析助手官网](https://www.guaikei.com) 升级按量套餐。**禁止同参重试，禁止擅自加大 limit。**

> **Q：支持 Windows/Mac/Linux 吗？**
>
> A：全平台支持，仅需安装 Node.js（16.14.0+）。

> **Q：支持批量抓多个账号吗？**
>
> A：当前版本一次抓取一个账号，多个账号请逐条执行。

## 🛑 错误处理与重试策略（AI 使用者必读）

### 遇到以下错误，立即停止操作并向用户报告

- **权限错误**（退出码 3，`AUTH_REQUIRED`/`AUTH_ERROR`）：TOKEN 未配置、无效或过期，提示用户重新配置，**不要重试**
- **套餐条数超限**（退出码 1，`PLAN_LIMIT`）：包月等套餐单次上限不足，转述 `message`，建议降 `--limit` 或升级；**不要同参重试**
- **余额不足**（退出码 1，`INSUFFICIENT_BALANCE`）：引导充值；**不要同参重试**
- **提交过频**（退出码 1，`RATE_LIMITED`）：稍后经用户同意再试；**不要立即重试**
- **日消费上限**（退出码 1，`DAILY_LIMIT`）：明日再试或到官网调整限额；**不要同参重试**
- **网络超时**：有 `request.id` 时用 `--id` 续查，默认最多 1 次；仍失败则停止并报告。调小 `--max-wait` 或大条数任务见 [references/errors.md](references/errors.md)

### 禁止行为

- ❌ 不要在收到权限错误、`PLAN_LIMIT`、`INSUFFICIENT_BALANCE`、`RATE_LIMITED`、`DAILY_LIMIT` 后继续同参或立即重试
- ❌ 不要在 API 返回明确错误码后擅自修改参数重试（`PLAN_LIMIT` 降 limit 须先征得用户同意）
- ❌ 不要在用户未明确要求的情况下自动调整搜索条件
- ❌ 不要编造数据。空结果是 `status:"empty"`、退出码 0，不要说成有结果

### 正确做法

- ✅ 遇到错误，向用户展示错误信息（`error_code` + `message`）
- ✅ 询问用户是否需要调整参数或重新尝试
- ✅ 网络超时优先用 `--id` 续查，默认最多 1 次后停止

---

## 📞 帮助与支持

- 🌐 **自助开通 TOKEN / 查阅使用帮助**：[抖音数据技能官网](https://www.guaikei.com)

> 🆕 [更新日志](references/changelog.md) ｜ [SECURITY.md](SECURITY.md) ｜ [options.md](references/options.md) ｜ [contract.md](references/contract.md) ｜ [errors.md](references/errors.md) ｜ Agent 执行卡 [SKILL.md](SKILL.md)
