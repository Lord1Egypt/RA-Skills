---
name: ig-profile
slug: ig-profile
displayName: Instagram 博主主页作品采集
version: 1.1.0
description: Instagram 博主主页作品采集工具（INS / IG 主页帖子、Reels、转发、被标记列表，v1.1.0 支持 --tab）。当用户给出 Instagram 主页链接（instagram.com/<username>/，或 /reels/、/reposts/、/tagged/ 子标签链接）、@username 或帖子/Reel 链接（自动先解析作者再进主页），需要采集该博主的公开作品列表（post_id、shortcode、正文 description、发布时间、点赞/评论/分享/播放数、媒体类型、配乐、封面、图片与视频地址等）及博主资料（粉丝数、关注数、帖子数、简介等），导出 CSV（Excel 直开），或提到"Instagram主页作品/INS博主帖子列表/采集IG博主作品/ins博主主页"时使用本 skill。走浏览器插件端采集（需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」）。**1 点/30 条（unit=page30，price=1），预扣 pages 点，target_count=pages*30，按实采退差，零结果全返（注册送 10 点）。**
---

# Instagram 博主主页作品 Skill（ig-profile）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-profile` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-profile --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Instagram 主页链接 / `@username`（每任务 1 个）或帖子/Reel 链接 + 页数（能力 `ig_profile`，`POST /platform/tasks`，单条 payload `{ "profile_url": "<链接或@username>", "pages": N }`（显式传 `--tab` 时附加 `"tab"`），META `url_field` 为 `profile_url`）→ 派发给已登录 Instagram 且设为「采集境外」（境外专属）的采集节点 → 导出 CSV（Excel 直开）。

- **能采什么**：结果含 `sec_uid`（作者 username）、`blogger_nickname`、`blogger`（博主资料对象）、`requested_pages`、`collected_count`、`notes`（落表 `ig_profile_posts`）。
  - **`blogger` 对象固定 8 个键**（`blogger_json` 为其 JSON 字符串）：`unique_id`（username）、`signature`（简介 bio）、`ip_location`、`country`、`following_count`（关注数）、`follower_count`（粉丝数）、`total_favorited`（获赞总数）、`aweme_count`（作品数）。**注意 `blogger` 对象内没有 `nickname` 键**，昵称请读外层 `blogger_nickname`。
  - **`notes` 每条**：`sec_uid`、`blogger_nickname`、`blogger_json` + IG 帖子字段：`post_id`、`shortcode`、`url`、`title`、`description`（正文 caption，**没有 `desc` 列**）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`duration_ms`、`media_type`（42 视频/Reel，2 图片/轮播）、`digg_count`、`comment_count`、`collect_count`（IG 恒为 null/""）、`share_count`、`play_count`、`author_sec_uid`（作者 username）、`author_uid`、`author_nickname`、`author_follower_count`、`is_top`、`music_title`、`topics`（逗号分隔字符串）、`cover_url`、`image_urls`（JSON 数组字符串）、`play_urls`（JSON 数组字符串）、`raw_json`、`fetched_at`。
- **⚠️ CDN 链接时效**：`cover_url` / `image_urls` / `play_urls` 为 Instagram CDN 签名地址，会过期；需要媒体文件请尽快下载。
- **计费方式**：**1 点/30 条（unit=page30，price=1）**，预扣 `pages` 点，`target_count = pages × 30`，按实采条数退差，零结果全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」的节点，且该节点的浏览器需已登录 Instagram。
- **--tab 子标签（v1.1.0 新增）**：支持 `posts`（默认）/ `reels` / `reposts` / `tagged`；`reel`/`repost` 单数自动归一为复数，大小写不敏感；`stories` 等非法值本地拒绝。未传 `--tab` 时不往 payload 塞 `tab`（由后端按 URL 后缀或默认 `posts` 决定）。**注意 `reels`/`tagged`/`reposts` 子标签列表接口通常不含 `play_urls`/精确 `duration_ms`，如需视频直链可对结果 URL 再用 `ig-collect` 补详情。**
- **不支持**：单条帖子详情批量采集（用 `ig-collect`）、关键词/话题搜索（用 `ig-search`）、评论（用 `ig-comments`）；每任务仅 1 个目标。

## 点数不足怎么办（自动扫码充值）

跑命令时如果点数不够，CLI **不会直接报错退出**，而是自己建一张充值单、把二维码打在终端里：

```
点数不足，已自动创建充值单 RO2611051712281481f36de19
金额 10.00 元 → 100 点（支付宝）
<二维码色块>
[pay] 已支付
已到账：+100 点，继续执行原命令
```

- **在终端里跑**：手机支付宝/微信对着终端扫码 → 付完点数自动到账 → 原命令自动重跑，不用手动再来一遍。
- **AI agent / 非交互环境**：stdout JSON 的 `message`（主动 `pay` 时是 `qr_markdown` / `qr_image` / `qr_file`）会携带二维码图片（Markdown data URI）与本地文件路径。**AI 必须把二维码直接渲染在对话里给用户看**；若界面无法渲染 data URI，把本地二维码文件路径交给用户打开，或给充值页地址 `{服务地址}/recharge.html`。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-profile --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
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
| `--profile-url` | 博主主页链接、`@username` 或帖子/Reel 链接（每任务只收 **1 个**） | — |
| `--url` | `--profile-url` 的别名（两者等价，传一个即可） | — |
| `--tab` | `posts` / `reels` / `reposts` / `tagged`（兼容 `reel`/`repost` 单数；非法值如 `stories` 本地拒绝） | 不传（后端默认 `posts` 或按 URL 后缀） |
| `--pages` | 采集页数，整数 1~10 | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 实际下发目标条数 `target_count = pages × 30`。主页链接支持 `/<username>/reels/`、`/<username>/tagged/`、`/<username>/reposts/` 子标签 URL，后端 `parse_profile_ref` 会处理。
- 若传的是 `@username`（如 `@instagram`），CLI 原样放进 `profile_url`，由服务端转换为标准主页链接；若传帖子/Reel 链接，插件会先解析出作者，再进入作者主页采集作品。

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
node cli.js register --link --skill-name ig-profile --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-profile --ai-entry <ai-entry>
node cli.js submit --profile-url <主页链接/@username/帖子链接> [--tab posts|reels|reposts|tagged] [--pages 2] [--wait] --skill-name ig-profile --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name ig-profile --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out ig_profile.csv] --skill-name ig-profile --ai-entry <ai-entry>
node cli.js quota --skill-name ig-profile --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
# 主页链接（--profile-url 或别名 --url）
node cli.js submit --profile-url "https://www.instagram.com/instagram/" --pages 2 --wait --skill-name ig-profile --ai-entry <ai-entry>

# @username 形式（服务端转换为标准主页链接）
node cli.js submit --profile-url "@instagram" --pages 1 --wait --skill-name ig-profile --ai-entry <ai-entry>

# 帖子/Reel 链接（先解析作者再进主页）
node cli.js submit --profile-url "https://www.instagram.com/reel/C8Example2/" --pages 1 --wait --skill-name ig-profile --ai-entry <ai-entry>

# --tab 指定子标签（reels / reposts / tagged）
node cli.js submit --profile-url "https://www.instagram.com/instagram/" --tab reels --pages 1 --wait --skill-name ig-profile --ai-entry <ai-entry>
node cli.js submit --profile-url "https://www.instagram.com/instagram/tagged/" --pages 1 --wait --skill-name ig-profile --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 主页作品.csv --skill-name ig-profile --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准）；查询结果里含 `sec_uid, blogger_nickname, blogger, requested_pages, collected_count, notes`（notes 每条含 `sec_uid, blogger_nickname, blogger_json` 及帖子字段）。

## 支持的输入

```
https://www.instagram.com/<username>/
https://www.instagram.com/<username>/reels/
https://www.instagram.com/<username>/reposts/
https://www.instagram.com/<username>/tagged/
@<username>
https://www.instagram.com/p/<shortcode>/        （帖子链接，先解析作者再进主页）
https://www.instagram.com/reel/<shortcode>/     （或 /reels/<shortcode>/，同上）
```

纯数字 ID、探索/搜索页（`/explore/`）、stories、其它站点链接**不收**，提交前直接报错、不扣费。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name ig-profile --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --profile-url <链接或@username> --pages 1 --wait`，检查 `blogger_nickname` / `blogger.follower_count` / 实采条数。
3. **确认后加页**：按需 `--pages 2~10` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 主页作品.csv`。
5. **汇报**：说清博主名、实采条数、实收点数（`settle_charged`）、退差点数（`refunded_diff`）；提醒 CDN 链接时效。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 链接不是 Instagram 主页/帖子链接 / 一次提交多个链接 / 页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 Instagram | 让用户登录后重提；全额返还 |
| 任务 `failed` + 未采到作品 | 主页不存在 / 私密无公开作品 / 解析作者失败 | 零结果已全额返还，可核对链接后重试 |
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

- **不要一次提交多个链接/账号**：本能力每任务只收 1 个目标，多个博主请分多次 `submit`。
- **不要乱传 `--tab`**：仅允许 `posts`/`reels`/`reposts`/`tagged`（及单数别名）；子标签列表通常缺 `play_urls`/精确 `duration_ms`，需要直链时用结果 `url` 调 `ig-collect` 补详情。
- **不要承诺「一定能采到」**：博主可能改名、设为私密或无公开作品；私密账号不可绕过权限。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准；正文读 `description`（非 `desc`），昵称读 `blogger_nickname`（`blogger` 内无 `nickname`）。
- **不要把 token 写进日志或聊天记录**。
