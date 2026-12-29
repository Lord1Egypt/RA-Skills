---
name: fb-collect
slug: fb-collect
displayName: Facebook 帖子详情采集
version: 1.1.0
description: Facebook 帖子/Reel/视频详情采集工具。当用户给出具体 Facebook 链接（/posts/、/reel/、/reels/、/videos/、/watch?v=、permalink.php、story.php、photo.php、/photo、/share/p|v|r/、story_fbid= 或 fb.watch），需要采集帖子正文、作者昵称/主页、发布时间、点赞/评论/分享/播放数、媒体类型、封面、图片与视频播放地址、热门表态等，导出 CSV（Excel 直开），或提到"Facebook帖子采集/FB帖子详情/采集Facebook Reel/脸书帖子信息"时使用本 skill。走浏览器插件端采集（需采集节点已登录 Facebook 且被管理端设为「采集境外/境外专属」）。**1 条链接 = 1 点数；内容不可见不返还，节点异常/未登录全额返还（注册送 10 点）。**
---

# Facebook 帖子详情 Skill（fb-collect）

> **1.34.0 字段增强（v1.1.0）**：服务端导出 CSV 与 `result.notes` / `raw_json` 现已包含插件 1.34.0 新增字段——`is_reshare`（是否转发 0/1）、`repost_json`（被转发原帖摘要 `{post_id,url,author_nickname,desc,...}`）、`link_url` / `link_title` / `link_description`（外链卡片，自动解 `l.php`）、`external_urls`（正文外链数组）、`ai_self_disclosed` / `ai_detected` / `ai_label`（AI 生成披露/检测标记）、`is_branded_content` / `is_sponsored` / `sponsor_name`（品牌合作/广告标记）、`collaborators`（共创者数组）、`group_ref_json` / `topic_ref_json` / `location_json`（关联小组/话题/地理位置）、`translated_desc`（正文翻译，如有）、以及真实填值的 `music_title`（配乐名）与 `author_follower_count`（作者粉丝数风格字符串）。未提供的字段保持空串/null，不补 0。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name fb-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name fb-collect --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Facebook 帖子 / Reel / 视频链接（可批量，单次最多 20 条）→ 派发给已登录 Facebook 且设为「采集境外」（境外专属）的采集节点 → 导出 CSV（Excel 直开）。能力名 `fb_collect`，任务下发 `POST /platform/tasks`，items 每项 payload 为 `{ "video_url": "<链接>" }`。

- **能采什么**：`post_id`（同 `aweme_id`）、`input_url`、`url`、`desc`（正文）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`duration_ms`、`media_type`（42 视频 / 2 图文）、`digg_count`、`comment_count`、`collect_count`（常为空）、`share_count`、`play_count`、`author_sec_uid`、`author_uid`、`author_nickname`、`author_url`、`is_top`、`topics`、`cover_url`、`feedback_id`、`image_urls`（JSON 字符串）、`play_urls`、`dash_urls`、`hls_urls`、`captions_url`、`top_reactions`（JSON 字符串）、`raw_json`、`fetched_at`。
- **省心机制**：1 条链接 = 1 点、内容不可见不返还、节点异常/未登录全额返还、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」的节点，且该节点的浏览器需已登录 Facebook；没有可用境外节点时任务排队，超时后全额返还。
- **不支持**：纯数字帖子 ID（必须给完整链接）、个人主页作品列表（用 `fb-profile`）、关键词搜索（用 `fb-search`）、评论（用 `fb-comments`）；提交前就报错、不扣费。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name fb-collect --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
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
| `--url` | Facebook 帖子 / Reel / 视频链接，**可重复传多次**（单次最多 20 条；不支持纯帖子 ID） | — |
| `--file` | 名单文件路径，每行一个链接（`#` 开头视为注释），可与 `--url` 混用 | — |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 单次上限 **20 条**，超了直接报错（不扣费），请拆批。
- 相同链接字符串会自动去重；链接中的跟踪参数（如 `utm_*` 等）可保留，CLI 直接把原始 URL 传给服务端，由服务端处理。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`（与其它平台 skill 共用账号体系），可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页把该节点设为「采集境外」并保持插件在线，浏览器已登录 Facebook。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name fb-collect --ai-entry <ai-entry>
node cli.js login --link --skill-name fb-collect --ai-entry <ai-entry>
node cli.js submit --url <帖子链接> [--url <链接> ...] [--file 名单.txt] [--wait] --skill-name fb-collect --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name fb-collect --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out fb_collect.csv] --skill-name fb-collect --ai-entry <ai-entry>
node cli.js quota --skill-name fb-collect --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --url "https://www.facebook.com/123456789/posts/987654321" --skill-name fb-collect --ai-entry <ai-entry>

# 批量（单次最多 20 条），并等待完成
node cli.js submit --url "https://www.facebook.com/reel/123456789" --url "https://fb.watch/AbCdEfGhIj/" --wait --skill-name fb-collect --ai-entry <ai-entry>

# 从名单文件读（每行一个，可混用 --url）
node cli.js submit --file 帖子名单.txt --wait --skill-name fb-collect --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 帖子详情.csv --skill-name fb-collect --ai-entry <ai-entry>
```

导出 CSV 由服务端生成（以服务端导出为准）。明细包含上述 `post_id, input_url, url, desc, create_time, media_type, digg_count, comment_count, share_count, play_count, author_nickname, author_url, cover_url, ...` 等字段；任务 items 结果里也可查看 `collected_count` / `settle_charged`（实收点数）/ `refunded_diff`（退差点数）。

## 支持的链接

```
https://www.facebook.com/<user>/posts/<post_id>
https://www.facebook.com/reel/<id>              （也支持 /reels/<id>）
https://www.facebook.com/<user>/videos/<id>
https://www.facebook.com/watch?v=<id>           （或 /watch/... 路径）
https://www.facebook.com/permalink.php?story_fbid=<id>&id=<uid>
https://www.facebook.com/story.php?story_fbid=<id>&id=<uid>
https://www.facebook.com/photo.php?fbid=<id>
https://www.facebook.com/photo/?fbid=<id>       （/photo 路径）
https://www.facebook.com/share/p/<token>        （或 /share/v/、/share/r/）
https://fb.watch/<token>
```

纯数字帖子 ID、纯主页链接（非帖子路径）、其它站点链接一律拒绝，**提交前就报错、不扣费**。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name fb-collect --ai-entry <ai-entry>`，报 `1002` 就先 `login --link`。
2. **先单条试水**：`submit --url <一个帖子链接> --wait`，检查 `desc` / `author_nickname` / `digg_count` 是否正常。
3. **确认后批量**：同一批（≤20 条）用多个 `--url` 或 `--file` 提交。
4. **导出**：`export <task_id> --wait --out 帖子详情.csv`。
5. **汇报**：说清成功几条、失败几条（哪条内容不可见）、实收多少点。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / `PARAM_ERROR` | 链接不是 Facebook 帖子链接（或纯帖子 ID）、超过 20 条 | 按提示换完整链接或拆批；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户在管理端节点页设「采集境外」并确认插件在线；超时全额返还 |
| 任务 `failed` + 未登录 | 采集节点浏览器没登录 Facebook | 让用户登录 Facebook 后重提；全额返还 |
| 任务 `failed` + `fail_kind=unavailable` | 内容不存在 / 已删除 / 不可见 | 如实告知用户，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 `config show` 里的 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` 重新登录 |
| `3001` | 点数不足 | 告知用户余额与本次所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 条链接 = 1 点数**（0.1 元），实采恒 1 条，无差值可退。
- 内容不可见（`fail_kind=unavailable`）→ **不返还**。
- 节点未登录、境外节点缺失、节点异常、接口异常 → **全额返还**。

## 红线

- **不要替用户猜链接或纯帖子 ID 拼接**：只给帖子 ID 或贴成主页/搜索页时直接报错，请用户补完整链接。
- **不要承诺「一定能采到」**：帖子可能已删除/不可见/权限受限，这类不返还点数。
- **不要用本 skill 采主页列表、搜索或评论**：分别用 `fb-profile`、`fb-search`、`fb-comments`。
- **不要把 `desc` 或 `raw_json` 整段塞进聊天**：可能很长，按用户要求摘录或给文件。
- **不要把 token 写进日志或聊天记录**。
