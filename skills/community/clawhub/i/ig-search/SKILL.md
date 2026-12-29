---
name: ig-search
slug: ig-search
displayName: Instagram 关键词搜索采集
version: 1.1.0
description: Instagram 关键词/话题搜索采集工具（INS / IG 搜索帖子、Reel，v1.1.0 起支持 #话题 与话题链接）。支持按关键词（最多 100 字，含 "#话题" 如 --keyword "#dogs"，# 原样保留）或 Instagram 关键词搜索链接（instagram.com/explore/search/keyword/?q=...）或话题链接（instagram.com/explore/tags/<tag>/）搜索公开帖子/Reel，返回 shortcode、正文 description、作者、点赞/评论/播放数、封面与媒体地址等并导出 CSV。当用户提到“Instagram搜索/INS搜索/IG搜帖子/IG关键词采集/ins按关键词找内容/IG Reel搜索”时使用本 skill。走标准 /api/v1、token 计费（1 点/20 条，unit=page20，按实采退差，真实 0 结果全额退差并成功返回）。需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」；不搜普通个人用户账号。
---

# Instagram 关键词搜索 Skill（ig-search）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-search --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交关键词（或搜索链接）+ 页数（能力 `ig_search`，`POST /platform/tasks`，payload `{ "keyword": "...", "pages": N }` 或 `{ "search_url": "https://www.instagram.com/explore/search/keyword/?q=...", "pages": N }`；META `url_field` 为 `keyword`）→ 派发给「采集境外（境外专属）」且已登录 Instagram 的采集节点 → 导出 CSV（Excel 直开）。

- **能采什么**：任务结果含 `keyword`、`requested_pages`、`collected_count`、`notes`；`notes` 每行 = `keyword` + IG 帖子字段（落表 `ig_search_items`）：`post_id`、`shortcode`、`url`、`title`、`description`（正文 caption，**没有 `desc` 列，读正文用 `description`**）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`duration_ms`、`media_type`（42 视频/Reel，2 图片/轮播）、`digg_count`、`comment_count`、`collect_count`（IG 恒为 null/""）、`share_count`、`play_count`、`author_sec_uid`（作者 username）、`author_uid`、`author_nickname`、`author_follower_count`、`is_top`、`music_title`、`topics`（逗号分隔）、`cover_url`、`image_urls`（JSON 数组字符串）、`play_urls`（JSON 数组字符串）、`raw_json`、`fetched_at`。
- **⚠️ CDN 链接时效**：`cover_url` / `image_urls` / `play_urls` 为 Instagram CDN 签名地址，会过期；需要媒体文件请尽快下载。若需某条帖子的更完整信息，可用其 `url` 再调 `ig-collect`。
- **关键词 / 话题 / 链接输入（v1.1.0 更新）**：
  - 普通关键词：`--keyword "coffee"` → payload `{ "keyword": "coffee", "pages": N }`。
  - **#话题**：`--keyword "#dogs"`（`#` 保留，原样下发）→ payload `{ "keyword": "#dogs", "pages": N }`。
  - **话题链接**：`--keyword "https://www.instagram.com/explore/tags/dogs/"`（或 `--search-url` 传入）→ CLI 自动归一为 payload `{ "keyword": "#dogs", "pages": N }`。
  - 关键词搜索页链接：`https://www.instagram.com/explore/search/keyword/?q=coffee` → 按 `search_url` 下发 `{ "search_url": "...", "pages": N }`。
  - 普通帖子链接请改用 `ig-collect`，博主主页链接请改用 `ig-profile`。
- **计费方式**：**1 点/20 条（unit=page20，price=1）**，预扣 `pages × price` 点，`target_count = pages × 20`，按实采条数退差；真实 0 结果（`items=[]`）为成功返回并全额退差；接口异常/节点异常全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」的节点，且该节点的浏览器需已登录 Instagram。

## 点数不足怎么办（自动扫码充值）

跑命令时如果点数不够，CLI **不会直接报错退出**，而是自己建一张充值单、把二维码打在终端里：

```
点数不足，已自动创建充值单 RO2611051712281481f36de19
金额 10.00 元 → 100 点（支付宝）
<二维码色块>
[pay] 已支付
已到账：+100 点，继续执行原命令
```

- **在终端里跑**：手机支付宝/微信对着终端扫码 → 付完点数自动到账 → 原命令自动重跑。
- **AI agent / 非交互环境**：stdout JSON 的 `message`（主动 `pay` 时是 `qr_markdown` / `qr_image` / `qr_file`）会携带二维码图片（Markdown data URI）与本地文件路径。**AI 必须把二维码直接渲染在对话里给用户看**；若界面无法渲染 data URI，把本地二维码文件路径交给用户打开，或给充值页地址 `{服务地址}/recharge.html`。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-search --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 点/20 条（0.1 元 / 20 条）**；按实采条数退差，真实零结果全返。
- 注册即送 **10 免费点数**（可预扣 10 页目标量）；充值或大量购买可享优惠，请联系客服 **18722121663**。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--keyword` | 搜索关键词（最多 100 字，支持 `#话题` 如 `#dogs`，`#` 保留）或 Instagram 搜索链接（`/explore/search/keyword/?q=...`）或话题链接（`/explore/tags/<tag>/`）（必填，除非用 `--search-url`） | — |
| `--search-url` | 可选：直接传 Instagram 关键词搜索链接（优先级高于 `--keyword`） | — |
| `--pages` | 采集页数，整数 1~10 | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 每个任务只对应 1 个关键词/搜索链接；多个关键词请分别 `submit`。
- 实际下发目标条数 `target_count = pages × 20`。
- 不支持 `--search-type`（IG 本能力只搜公开帖子/Reel 内容，不搜主页/小组/活动/找人）。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 Instagram。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name ig-search --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "coffee" [--pages 2] [--wait] --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "#dogs" --pages 2 --wait --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "https://www.instagram.com/explore/tags/dogs/" --wait --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "https://www.instagram.com/explore/search/keyword/?q=coffee" --pages 2 --wait --skill-name ig-search --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name ig-search --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out ig_search.csv] --skill-name ig-search --ai-entry <ai-entry>
node cli.js quota --skill-name ig-search --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --keyword "AI art" --pages 2 --wait --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "coffee" --pages 1 --wait --skill-name ig-search --ai-entry <ai-entry>
node cli.js submit --keyword "https://www.instagram.com/explore/search/keyword/?q=coffee" --wait --skill-name ig-search --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 搜索结果.csv --skill-name ig-search --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准）：
- 汇总区主要列：`client_id,keyword,status,collected_count,requested_pages,settle_charged,refunded_diff,fail_reason`。
- 明细区（落表 `ig_search_items`）：`keyword` + `post_id, shortcode, url, title, description, create_time, duration_ms, media_type, digg_count, comment_count, share_count, play_count, author_sec_uid, author_nickname, author_follower_count, music_title, topics, cover_url, image_urls, play_urls, raw_json, fetched_at` 等列。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name ig-search --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --keyword "<关键词>" --pages 1 --wait`，检查结果条数与相关性。
3. **确认后加页**：按需 `--pages 2~10` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 搜索结果.csv`。
5. **汇报**：说清实采条数、实收点数（`settle_charged`）、退差点数（`refunded_diff`）、是否零结果返还；提醒 CDN 链接时效。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 关键词为空/超长（>100 字）、传了非搜索页链接、页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 Instagram | 让用户登录后重提；全额返还 |
| `collected_count = 0` 且任务成功 | 关键词真实无结果 / 页面未加载出结果 | 已全额退差，可换关键词重试 |
| 任务 `failed` + 业务不可用 | 搜索内容不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 点/20 条（unit=page20，price=1）**，预扣 `pages × 1` 点，`target_count = pages × 20`。
- 实采不足目标条数 → 按实采条数折算退差（`refunded_diff`）。
- 真实零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**（真实零结果按成功任务返回并退差）。
- 内容业务侧不可用（`fail_kind=unavailable`）→ **不返还**。

## 红线

- **不要拿普通帖子/主页链接当搜索关键词**：普通帖子用 `ig-collect`、主页作品用 `ig-profile`；链接形式仅支持 Instagram 关键词搜索页（`/explore/search/keyword/?q=`）和话题页（`/explore/tags/<tag>/`，v1.1.0 起）。
- **不要搜「找人」**：本能力面向公开帖子/Reel 搜索，不提供普通个人用户账号搜索。
- **不要承诺「一定能搜到」**：结果受关键词与 Instagram 搜索页影响，真实零结果会全额退点但不保证有数。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准；正文列是 `description` 不是 `desc`。
- **不要把 token 写进日志或聊天记录**。
