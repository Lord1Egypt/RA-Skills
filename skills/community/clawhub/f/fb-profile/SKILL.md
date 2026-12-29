---
name: fb-profile
slug: fb-profile
displayName: Facebook 主页作品采集
version: 1.1.0
description: Facebook 主页作品采集工具。当用户给出 Facebook 主页链接（facebook.com/<username>、/profile.php?id=...、/people/... 等）或帖子/Reel 链接（自动先解析作者再进主页），需要采集该主页的作品列表（post_id、正文、发布时间、点赞/评论/分享/播放数、媒体类型、封面、图片与播放地址等）及博主信息，导出 CSV（Excel 直开），或提到"Facebook主页作品/FB主页帖子列表/采集脸书用户帖子"时使用本 skill。走浏览器插件端采集（需采集节点已登录 Facebook 且被管理端设为「采集境外/境外专属」）。**1 点/30 条（unit=page30，price=1），预扣 pages 点，target_count=pages*30，按实采退差，零结果全返（注册送 10 点）。**
---

# Facebook 主页作品 Skill（fb-profile）

> **1.34.0 字段增强（v1.1.0）**：除时间线作品新增 `is_reshare/repost_json/link_url/external_urls/ai_*/is_sponsored/sponsor_name/collaborators/group_ref_json/topic_ref_json/location_json/translated_desc/music_title/author_follower_count` 外，`blogger_json`（以及 `result.blogger`）现在会补充 **8 个商家/主页资料键**：`phone`（公开电话）、`email`（公开邮箱）、`address`（公开地址）、`price_range`（价位）、`links`（外部链接数组）、`recommend_pct`（推荐率如 `"74"`）、`review_count`（评价数纯数字字符串如 `"1234"`）、`cover_url`（封面图）。未公开填写的联系方式保持 `""` 或 `[]`，不要补 0 或编造。需要单独分析博主联系方式时读取 `blogger_json` 解析即可。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name fb-profile` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name fb-profile --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Facebook 主页链接（每任务 1 个）或帖子/Reel 链接 + 页数（能力 `fb_profile`，`POST /platform/tasks`，单条 payload `{ profile_url, pages }`）→ 派发给已登录 Facebook 且设为「采集境外」（境外专属）的采集节点 → 导出 CSV（Excel 直开）。

- **能采什么**：结果含 `profile_url, sec_uid, blogger_nickname, requested_pages, collected_count, notes`；`notes` 每条含帖子字段（`post_id`、`desc`、`create_time`、`duration_ms`、`media_type`（42 视频 / 2 图文）、`digg_count`、`comment_count`、`collect_count`、`share_count`、`play_count`、`author_nickname`、`author_url`、`cover_url`、`image_urls`、`play_urls` 等）以及 `blogger_json` 等博主信息字段。
- **计费方式**：**1 点/30 条（unit=page30，price=1）**，预扣 `pages` 点，`target_count = pages × 30`，按实采条数退差，零结果全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」的节点，且该节点的浏览器需已登录 Facebook。
- **不支持**：单条帖子详情批量采集（用 `fb-collect`）、关键词搜索（用 `fb-search`）、评论（用 `fb-comments`）；每任务仅 1 个链接，无 tab 参数。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name fb-profile --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 点/30 条（0.1 元 / 30 条）**；按实采条数退差，零结果全返。
- 注册即送 **10 免费点数**；充值或大量购买可享优惠，请联系客服 **18722121663**。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--profile-url` | 主页链接或帖子/Reel 链接（每任务只收 **1 个**） | — |
| `--url` | `--profile-url` 的别名（两者等价，传一个即可） | — |
| `--pages` | 采集页数，整数 1~10 | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 没有 tab / 标签页参数；实际下发目标条数 `target_count = pages × 30`。
- 若传的是帖子/Reel 链接，插件会先解析出作者，再进入作者主页采集作品。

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
node cli.js register --link --skill-name fb-profile --ai-entry <ai-entry>
node cli.js login --link --skill-name fb-profile --ai-entry <ai-entry>
node cli.js submit --profile-url <主页或帖子链接> [--pages 2] [--wait] --skill-name fb-profile --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name fb-profile --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out fb_profile.csv] --skill-name fb-profile --ai-entry <ai-entry>
node cli.js quota --skill-name fb-profile --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
# 主页链接（--profile-url 或别名 --url）
node cli.js submit --profile-url "https://www.facebook.com/Meta" --pages 2 --wait --skill-name fb-profile --ai-entry <ai-entry>
node cli.js submit --url "https://www.facebook.com/profile.php?id=100044569368999" --pages 1 --wait --skill-name fb-profile --ai-entry <ai-entry>

# 帖子/Reel 链接（先解析作者再进主页）
node cli.js submit --profile-url "https://www.facebook.com/reel/123456789" --pages 1 --wait --skill-name fb-profile --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 主页作品.csv --skill-name fb-profile --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准）；查询结果里含 `profile_url, sec_uid, blogger_nickname, requested_pages, collected_count, notes`（notes 每条含帖子字段及 `blogger_json`）。

## 支持的链接

```
https://www.facebook.com/<username>
https://www.facebook.com/profile.php?id=<uid>
https://www.facebook.com/people/<name>/<id>
https://www.facebook.com/<user>/posts/<post_id>   （或帖子/Reel 链接，先解析作者再进主页）
https://www.facebook.com/reel/<id>
```

纯数字 ID、其它站点链接**不收**，提交前直接报错、不扣费。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name fb-profile --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --profile-url <链接> --pages 1 --wait`，检查 `blogger_nickname` / 实采条数。
3. **确认后加页**：按需 `--pages 2~10` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 主页作品.csv`。
5. **汇报**：说清博主名、实采条数、实收点数（`settle_charged`）。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 链接不是 Facebook 链接 / 一次提交多个链接 / 页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 Facebook | 让用户登录后重提；全额返还 |
| 任务 `failed` + 未采到作品 | 主页不存在 / 无公开作品 / 解析作者失败 | 零结果已全额返还，可核对链接后重试 |
| 任务 `failed` + 业务不可用 | 内容不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 点/30 条（unit=page30，price=1）**，预扣 `pages × 1` 点，`target_count = pages × 30`。
- 实采不足目标条数 → 按实采条数折算退差（`refunded_diff`）。
- 零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**。
- 内容业务侧不可用（`fail_kind=unavailable`）→ **不返还**。

## 红线

- **不要一次提交多个链接**：本能力每任务只收 1 个链接，多个主页请分多次 `submit`。
- **不要传 `--tab` 或猜测标签页**：Facebook 主页采集无 tab 参数。
- **不要承诺「一定能采到」**：主页可能不存在、无公开作品或限制访问。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准。
- **不要把 token 写进日志或聊天记录**。
