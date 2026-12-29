---
name: fb-search
slug: fb-search
displayName: Facebook 多类型搜索采集
version: 1.1.0
description: Facebook 多类型搜索采集工具（插件 1.34.0 扩展 fb_search 的 search_type）。支持按关键词或 Facebook 搜索/话题链接搜索公开帖子(posts，默认)、主页(pages)、小组(groups)、活动(events)、视频(videos) 与话题页(hashtag，含 posting_people_count 讨论人数)。当用户提到“Facebook搜索/FB搜帖子/FB搜主页或小组或活动/FB搜视频/Reel/脸书话题热度/按关键词找Facebook内容”时使用本 skill。导出对应 CSV。走标准 /api/v1、token 计费（1 点/20 条或实体，unit=page20，按实采退差，非 posts 真实 0 结果全额退差）。**非 posts 类型需节点插件 >=1.34.0（服务端按 fb_group feature 自动门禁只派给新版节点）；不搜普通个人用户、不采小组成员名单。**
---

# Facebook 多类型搜索 Skill（fb-search）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name fb-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name fb-search --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交关键词/搜索链接 + `search_type` + 页数（能力 `fb_search`，`POST /platform/tasks`，payload `{ keyword, search_type?, pages }`）→ 派发给「采集境外（境外专属）」且已登录 Facebook 的采集节点 → 导出 CSV（Excel 直开）。

### 六种 search_type（1.34.0）

| `--search-type` | 搜索对象 | 回传元素结构 / CSV 主要列 | 备注 |
|---|---|---|---|
| `posts`（默认） | 公开帖子 | Story 帖子字段：`post_id, url, description, create_time, digg_count, comment_count, share_count, play_count, author_nickname, ...` | 兼容旧版节点 |
| `pages` | 主页/Page | 实体字段：`id, name, url, category, follower_count, follower_text, is_verified, snippet`（CSV 平铺这些列） | **需 1.34.0+ 节点** |
| `groups` | 小组 | 实体字段：`id, name, url, privacy, member_count, member_text, activity_text, snippet` | **需 1.34.0+ 节点**；不含成员名单；若要组内帖子请用 `fb-group` |
| `events` | 活动 | 实体字段：`id, name, url, time_text, going_text, interested_text, location_text, snippet` | **需 1.34.0+ 节点**；摘要字段不全时用活动 URL 再调 `fb-event` 补全详情 |
| `videos` | 视频/Reel | Story 结构（含 `item_type=video` 或骨架视频字段），CSV 落 `fb_search_items` | **需 1.34.0+ 节点**；部分骨架卡片的正文/增强字段较少，需要完整详情可对 `url` 补 `fb-collect` |
| `hashtag` | 话题页 | Story 结构（元素 `url` 为 `/reel/<id>/`），另回传 `hashtag`、`posting_people_count`（讨论人数整数或 null）、`posting_people_text` | **需 1.34.0+ 节点**；首屏卡片 `desc` 常为空、`duration_ms` 常为 0 属数据源投影限制，要正文/时长请对 `url` 补 `fb-collect` |

- **链接输入**：`--keyword` 可传普通关键词，也可传 `https://www.facebook.com/search/pages/?q=coffee`（自动推断类型并从 `q` 提取词）或 `https://www.facebook.com/hashtag/technology` / `/watch/hashtag/...` 话题链接（自动推断 `hashtag` 并提取话题名）。普通帖子/主页链接请改用 `fb-collect`/`fb-profile`。
- **计费方式**：所有 `search_type` 统一 **1 点/20 条或实体（unit=page20）**，预扣 `pages × price` 点，`target_count = pages × 20`，按实采条数退差；非 `posts` 类型真实 0 结果（`items=[]`）为成功返回并全额退差；接口异常全额返还。
- **版本门禁**：非 `posts` 类型服务端自动只派给 `features` 含 `fb_group`（即已升级 1.34.0）的境外专属节点；若长时间排队无节点，提示用户把插件升级到 1.34.0 并在 `chrome://extensions` 点「重新加载」。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name fb-search --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 点/20 条（0.1 元 / 20 条）**；按实采条数退差，零结果全返。
- 注册即送 **10 免费点数**（可预扣 10 页目标量）；充值或大量购买可享优惠，请联系客服 **18722121663**。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--keyword` | 搜索关键词（最多 100 字）或 Facebook 搜索页/话题链接（必填） | — |
| `--search-type` | `posts` / `pages` / `groups` / `events` / `videos` / `hashtag`（兼容单数/`reel`/`tag` 别名） | 由链接推断或 `posts` |
| `--pages` | 采集页数，整数 1~10 | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 每个任务只对应 1 个关键词；多个关键词请分别 `submit`。
- 实际下发目标条数 `target_count = pages × 20`。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 Facebook。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name fb-search --ai-entry <ai-entry>
node cli.js login --link --skill-name fb-search --ai-entry <ai-entry>
node cli.js submit --keyword "AI news" [--pages 2] [--wait] --skill-name fb-search --ai-entry <ai-entry>
node cli.js submit --keyword "coffee" --search-type pages --pages 1 --wait --skill-name fb-search --ai-entry <ai-entry>
node cli.js submit --keyword "technology" --search-type hashtag --pages 1 --wait --skill-name fb-search --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name fb-search --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out fb_search.csv] --skill-name fb-search --ai-entry <ai-entry>
node cli.js quota --skill-name fb-search --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --keyword "AI news" --pages 2 --wait --skill-name fb-search --ai-entry <ai-entry>
node cli.js submit --keyword "coffee" --search-type pages --wait --skill-name fb-search --ai-entry <ai-entry>
node cli.js submit --search-type hashtag --keyword "#technology" --wait --skill-name fb-search --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 搜索结果.csv --skill-name fb-search --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准）：
- 汇总区主要列：`client_id,keyword,status,collected_count,requested_pages,settle_charged,refunded_diff,fail_reason`。
- `posts`/`videos`/`hashtag` 明细区：`keyword, search_type` + 完整 Story 列（含 1.34.0 新增的 `is_reshare, repost_json, link_url, external_urls, ai_self_disclosed, ai_label, is_sponsored, collaborator/location 等 JSON 列` 与 `raw_json`）。
- `pages`/`groups`/`events` 明细区：按实体平铺输出 `keyword, search_type, item_type, id, name, url, category/privacy/follower_count/member_count/time_text/going_text/location_text, snippet` 等列（来自完整实体回传，未识别字段为空串而非 0）。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name fb-search --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --keyword "<关键词>" --pages 1 --wait`，检查结果条数与相关性。
3. **确认后加页**：按需 `--pages 2~10` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 搜索结果.csv`。
5. **汇报**：说清实采条数、实收点数（`settle_charged`）、是否零结果返还。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 关键词为空/超长、传了普通帖子/主页链接当搜索词、`search_type` 非法、页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 Facebook | 让用户登录后重提；全额返还 |
| `collected_count = 0` | 关键词无结果 / 页面未加载出结果 | 已全额返还，可换关键词重试 |
| 任务 `failed` + 业务不可用 | 搜索内容不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 点/20 条（unit=page20，price=1）**，预扣 `pages × 1` 点，`target_count = pages × 20`。
- 实采不足目标条数 → 按实采条数折算退差（`refunded_diff`）。
- 零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**。
- 内容业务侧不可用（`fail_kind=unavailable`）→ **不返还**。

## 红线

- **不要拿普通帖子/主页链接当搜索关键词**：普通帖子用 `fb-collect`、主页作品用 `fb-profile`；只有 Facebook 搜索页链接（`/search/...?q=`）与话题链接支持直接输入。
- **不要搜「找人」或成员名单**：本能力面向公开内容/主页/小组/活动元信息，不提供普通个人用户搜索、小组成员名单或参加者名单。
- **不要承诺「一定能搜到」**：结果受关键词与 Facebook 搜索页影响，零结果只退点不保证有数。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准。
- **不要把 token 写进日志或聊天记录**。
