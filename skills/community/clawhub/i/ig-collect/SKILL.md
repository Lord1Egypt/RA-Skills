---
name: ig-collect
slug: ig-collect
displayName: Instagram 帖子详情采集
version: 1.0.0
description: Instagram 帖子/Reel 详情采集工具（INS / IG）。当用户给出具体 Instagram 链接（instagram.com/p/<shortcode>/、/reel/<shortcode>/、/reels/<shortcode>/），需要采集 IG 帖子正文、shortcode、作者昵称/用户名/粉丝数、发布时间、点赞/评论/分享/播放数、媒体类型（图片/视频/轮播）、配乐、话题、封面、图片与视频播放地址等，导出 CSV（Excel 直开），或提到"Instagram帖子采集/INS帖子详情/IG Reel采集/采集IG帖子/ins作品信息"时使用本 skill。走浏览器插件端采集（需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」）。**1 条链接 = 1 点数；内容不可见不返还，节点异常/未登录全额返还（注册送 10 点）。**
---

# Instagram 帖子详情 Skill（ig-collect）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-collect --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Instagram 帖子 / Reel 链接（可批量，单次最多 20 条）→ 派发给已登录 Instagram 且设为「采集境外」（境外专属）的采集节点 → 导出 CSV（Excel 直开）。能力名 `ig_collect`，任务下发 `POST /platform/tasks`，items 每项 payload 为 `{ "video_url": "<链接>" }`（META `url_field` 为 `video_url`）。

- **能采什么（`result.notes` 与 CSV 导出列，落表 `ig_post_details`）**：`post_id`（IG media 十进制 pk 字符串，等同 `aweme_id` 口径）、`shortcode`、`url`、`title`、`description`（帖子正文/caption，**注意没有 `desc` 列，读正文请用 `description`**）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`duration_ms`、`media_type`（42 视频/Reel，2 图片/轮播图）、`digg_count`、`comment_count`、`collect_count`（IG 无收藏数，恒为 null/""）、`share_count`、`play_count`、`author_sec_uid`（作者 username）、`author_uid`、`author_nickname`、`author_follower_count`、`is_top`（0/1）、`music_title`（配乐名）、`topics`（逗号分隔字符串）、`cover_url`、`image_urls`（JSON 数组字符串）、`play_urls`（JSON 数组字符串）、`raw_json`、`fetched_at`。
- **⚠️ CDN 链接时效**：Instagram 的图片/视频 CDN 地址（`image_urls`、`play_urls`、`cover_url`）带签名会过期，用户需要原图/视频时请**尽快下载保存**，不要当作永久链接。
- **省心机制**：1 条链接 = 1 点、内容不可见不返还、节点异常/未登录全额返还、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」（境外专属）的节点，且该节点的浏览器需已登录 Instagram；没有可用境外节点时任务排队，超时后全额返还。
- **不支持**：纯 shortcode 或纯数字 ID（必须给完整链接）、个人主页作品列表（用 `ig-profile`）、关键词搜索（用 `ig-search`）、评论（用 `ig-comments`）；提交前就报错、不扣费。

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
- **AI agent / 非交互环境**（管道、重定向、AI IDE 内）：CLI 不阻塞等待，stdout JSON 的 `message`（主动执行 `pay` 命令时是返回的 `qr_markdown` / `qr_image` / `qr_file` 字段）里会直接携带二维码图片（Markdown 图片语法，data URI）与本地二维码文件路径。**AI 必须把二维码直接渲染在对话里给用户看**：原样输出 message 中的 Markdown 图片（`![充值二维码](data:image/...)`），用户在 WorkBuddy / Trae 等 AI 工具的对话界面里即可看到二维码并扫码；若界面无法渲染 data URI 图片，把 message 里的本地二维码文件路径交给用户打开，或给充值页地址 `{服务地址}/recharge.html`。付款后点数自动到账，重跑原命令即可。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-collect --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 条链接 0.1 元**（1 条 = 1 点数）。
- 注册即送 **10 免费点数**，充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--url` | Instagram 帖子 / Reel 链接，**可重复传多次**（单次最多 20 条；不支持纯 shortcode / ID） | — |
| `--file` | 名单文件路径，每行一个链接（`#` 开头视为注释），可与 `--url` 混用 | — |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 单次上限 **20 条**，超了直接报错（不扣费），请拆批。
- 相同归一化链接会自动去重；CLI 会把链接归一化为干净的 `https://www.instagram.com/p/<code>/` 或 `https://www.instagram.com/reel/<code>/` 再提交。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`（与其它平台 skill 共用账号体系），可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页把该节点设为「采集境外」并保持插件在线，浏览器已登录 Instagram。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name ig-collect --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-collect --ai-entry <ai-entry>
node cli.js submit --url <帖子链接> [--url <链接> ...] [--file 名单.txt] [--wait] --skill-name ig-collect --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name ig-collect --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out ig_collect.csv] --skill-name ig-collect --ai-entry <ai-entry>
node cli.js quota --skill-name ig-collect --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --url "https://www.instagram.com/p/C8Example1/" --skill-name ig-collect --ai-entry <ai-entry>

# 批量（单次最多 20 条），并等待完成；/reels/ 会自动归一化为 /reel/
node cli.js submit --url "https://www.instagram.com/reel/C8Example2/" --url "https://www.instagram.com/reels/C8Example3/" --wait --skill-name ig-collect --ai-entry <ai-entry>

# 从名单文件读（每行一个，可混用 --url）
node cli.js submit --file 帖子名单.txt --wait --skill-name ig-collect --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 帖子详情.csv --skill-name ig-collect --ai-entry <ai-entry>
```

导出 CSV 由服务端生成（以服务端导出为准）。明细包含上述 `post_id, shortcode, url, title, description, create_time, media_type, digg_count, comment_count, share_count, play_count, author_sec_uid, author_nickname, author_follower_count, music_title, cover_url, image_urls, play_urls, ...` 等字段；任务 items 结果里也可查看 `collected_count` / `settle_charged`（实收点数）/ `refunded_diff`（退差点数）。

## 支持的链接

```
https://www.instagram.com/p/<shortcode>/
https://www.instagram.com/reel/<shortcode>/
https://www.instagram.com/reels/<shortcode>/     （自动归一化为 /reel/<shortcode>/）
```

纯 shortcode、纯数字 ID、纯个人主页链接、搜索页、stories 链接、其它站点链接一律拒绝，**提交前就报错、不扣费**。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name ig-collect --ai-entry <ai-entry>`，报 `1002` 就先 `login --link`。
2. **先单条试水**：`submit --url <一个帖子链接> --wait`，检查 `description` / `shortcode` / `author_nickname` / `digg_count` 是否正常。
3. **确认后批量**：同一批（≤20 条）用多个 `--url` 或 `--file` 提交。
4. **导出**：`export <task_id> --wait --out 帖子详情.csv`。
5. **汇报**：说清成功几条、失败几条（哪条内容不可见）、实收多少点；提醒用户媒体 CDN 链接有时效需及时下载。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / `PARAM_ERROR` | 链接不是 Instagram 帖子/Reel 链接（或纯 shortcode）、超过 20 条 | 按提示换完整链接或拆批；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户在管理端节点页设「采集境外」并确认插件在线；超时全额返还 |
| 任务 `failed` + 未登录 | 采集节点浏览器没登录 Instagram | 让用户登录 Instagram 后重提；全额返还 |
| 任务 `failed` + `fail_kind=unavailable` | 内容不存在 / 已删除 / 私密不可见 | 如实告知用户，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 `config show` 里的 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` 重新登录 |
| `3001` | 点数不足 | 告知用户余额与本次所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 条链接 = 1 点数**（0.1 元），实采恒 1 条，无差值可退。
- 内容不可见（`fail_kind=unavailable`）→ **不返还**。
- 节点未登录、境外节点缺失、节点异常、接口异常 → **全额返还**。

## 红线

- **不要替用户猜链接或用 shortcode 拼接假装用户给了链接**：只给 shortcode 或贴成主页/搜索页时直接报错，请用户补完整链接。
- **不要承诺「一定能采到」**：帖子可能已删除/私密不可见/权限受限，这类不返还点数。
- **不要用本 skill 采主页列表、搜索或评论**：分别用 `ig-profile`、`ig-search`、`ig-comments`。
- **读正文用 `description` 而不是 `desc`**；不要把 `description` 或 `raw_json` 整段塞进聊天：可能很长，按用户要求摘录或给文件。
- **不要把 token 写进日志或聊天记录**。
