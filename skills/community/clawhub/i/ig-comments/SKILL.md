---
name: ig-comments
slug: ig-comments
displayName: Instagram 帖子评论采集（会话制）
version: 1.0.0
description: Instagram 帖子/Reel 评论采集工具（INS / IG 评论区、楼中楼回复，分步会话制）。当用户需要采集 Instagram 帖子下的评论——评论者昵称/用户名/ID、评论正文、评论图片、点赞数、回复数、楼中楼回复、IP 属地、发布时间，导出评论 CSV（Excel 直开），或提到"Instagram评论/INS评论/IG评论区/ig评论采集/ins帖子下面大家在说什么"时使用本 skill。走浏览器插件端采集（需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」）。分步会话制：start 建会话（免费探测标题、作者、评论总数），之后按步采集：默认只采一级主评论（子评论开关默认关闭），用户需要子评论/楼中楼回复并同意额外扣点后加 --with-subs 建会话，再用 expand 对指定主评论展开回复、sub 自动逐楼推进二级回复；★每步 1 点数、本步 0 条自动返还、内容不可见（unavailable）不返还、未登录/风控/节点异常返还；每步实时返回增量结果，由 AI 询问用户是否继续（注册送 10 点）。适合 Instagram 内容舆情分析、评论区观点提炼、竞品口碑调研。
---

# Instagram 帖子评论采集 Skill（ig-comments，会话制）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-comments` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-comments --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI，供 AI agent 调用：**分步会话制**采集 Instagram 帖子 / Reel 评论（能力名 `ig_comments`，会话端点前缀 `/api/v1/ig/comments/sessions`）。先 `start`（免费探测标题/作者/评论总数，带 `X-Session-Async: 1` 两段式建会话，立即返回 status=probing，用 `wait` 等就绪），再按步采评论 —— 每一步返回增量结果，由 agent 决定是否继续。全部评论可导出 CSV（BOM 头，Excel 直开不乱码）。Web 端会话页为 `/ig-comment-sessions.html`。

- **能采什么**：一级评论（主评论）默认开启；二级回复（楼中楼 / 子评论）**为可选开关，默认关闭**。评论字段（平铺列，非 `user.*` 嵌套）：`post_id`、`cid`（评论 ID）、`root_cid`、`parent_id`、`reply_to_cid`（父评论 cid）、`nickname`（评论者昵称）、`uid`、`sec_uid`、`commenter_unique_id`（评论者用户名/username）、`text`（评论正文）、`image_urls`（评论图片）、`digg_count`（点赞数）、`ip_label`（IP 属地）、`reply_comment_total`（回复数）、`create_time`（格式化时间字符串 `YYYY-MM-DD HH:mm:ss`）、`create_time_epoch`（时间戳）、`stick_position`、`author_digged`（作者是否点赞）、`raw_json`。**无 `feedback_id`，也无 FB 专属的 `is_pinned`/`badges`/`translated_text` 等扩展列**（置顶看 `stick_position`）。
- **★ 子评论开关（默认关闭，开启前先问用户）**：
  - 默认 `start --url <链接>` 建的是 `mode=main` 会话，**只采一级主评论**：`page` 不返回 `expandable`（返回 `[]`）、主评论内嵌的预览回复也不落库、不返回，调用 `expand` / `sub` 会被服务端拒绝（不扣费）。
  - 若用户提到要采**子评论 / 回复 / 楼中楼**，或你想补充采集回复：**先用一句话告诉用户「子评论需单独开启，每次展开/推进额外扣 1 点（0 条返还），是否开启？」**，用户同意后用 `start --url <链接> --with-subs` 建会话（服务端 `mode=both`，开启子评论）。
  - 子评论开关只能在 `start` 建会话时选定，会话中途不能切换；若默认会话已采了部分主评论后用户又想采子评论，需新建一个 `--with-subs` 会话继续采。
  - HTTP 直连时请求体字段为 `{"url": "...", "mode": "main"|"both"|"sub"}`（CLI 的 `--with-subs` 即传 `mode=both`；也可用 `--mode main|both|sub` 显式指定，`sub` 为仅 `type=sub` 步进模式）。
- **★ 评论挂接规则（Instagram 口径）**：主评论的 `cid` 是评论 ID；`--expand --root <cid>` 传评论 `cid` 字符串（`root_cid` 同口径）；回复的 `reply_to_cid` / `root_cid` 指向父评论或主评论。不要自己编造 ID。
- **★ 会话公开字段**：含 `shortcode`（IG 短码，**汇总/导出里替代 feedback_id 的帖子标识**）、`post_id`（IG media 数字 aweme_id 字符串，另有 `aweme_id` 别名）、`url`/`video_url`、`title`（标题或正文摘要）、`author_nickname`（作者昵称）、`metrics.comment_count`（评论总数）。会话 JSON 中**用 `shortcode` 而不是 `feedback_id`**。
- **★ 每步 1 点数**：`probe`（建会话探测）免费；`page`（主评论翻页）、`expand`（对指定主评论展开一批回复）、`sub`（自动逐楼推进二级回复）每步扣 1 点；本步 0 条自动返还；`no_more` 时不扣费。步进类型为 `page|expand|sub`。
- **★ 评论总数仅供参考**：`metrics.comment_count` 是页面显示的评论数，不能用来精确估算页数；翻页只看 `has_more_main`，展开进度看 `expand_pending` / `expand_done` / `sub_has_more`。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页设为「采集境外」的节点，且该节点的浏览器需已登录 Instagram。
- **不支持**：纯 shortcode / 纯数字 ID（必须给完整帖子链接）、个人主页链接、搜索页、stories、其它站点链接；`start` 时直接报错、不扣费。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-comments --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **每步 1 点数 = 0.1 元**（`page` 一页主评论 / `expand` 一次展开 / `sub` 一轮逐楼推进）。
- 用 `start` 探测（probe）、`wait`、`status`、`comments`、`export`、`finish`、`sessions` **都不扣费**。
- 注册即送 **10 免费点数** = 10 步。
- 充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## 分步采集流程（核心）

```
start --url <帖子链接>          免费：建会话（mode=main，默认只采主评论），返回 status=probing
start --url <链接> --with-subs  免费：建"主评论+子评论"会话（mode=both，开启子评论开关，先问用户）
wait --session <id>             免费：等探测就绪（probing → active），返回标题/作者/评论总数
  ↓  （把标题/作者/评论总数报给用户，问要不要采）
step --session <id> --page      扣 1 点：采下一页主评论（mode=main 不返回内嵌回复和 expandable）
  ↓  （mode=main 到此为主评论翻页；mode=both 报可展开回复列表，继续前先问用户）
step --session <id> --expand --root <主评论cid>   扣 1 点：对某楼展开一批回复（需 --with-subs）
step --session <id> --sub       扣 1 点：自动逐楼推进二级回复（需 --with-subs）
  ↓
comments --session <id>         免费：拉本会话已累计的评论明细（分页查看）
export --session <id>           免费：导出累计评论 CSV
finish --session <id>           主动结束（空闲 3 分钟也会自动过期，不额外扣费）
```

- 一个会话只对应**一个帖子**。要多帖子请分别 `start`。
- 会话空闲 **3 分钟**自动过期，过期后不能再 `step`，已采到的评论仍在（可继续 `comments` / `export`）。
- 会话状态/就绪返回里含 `mode`（`main` = 子评论关闭 / `both` = 已开启子评论 / `sub` = 仅 sub 步进）。
- `page` 步返回：`page_no`、`mode`、`comments`、`has_more_main`、`expandable`（仅 `mode=both` 非空：可展开楼列表 `root_cid` / `sub_count` / `subs_collected` / `has_more`；`mode=main` 恒为 `[]`）、`mains_collected`、`subs_collected`、`charged_steps`、`refunded_this_step`。
- `expand` 步返回：`root_cid`、`comments`、`sub_has_more`、`subs_collected_for_root`、`subs_remaining_estimate`、`charged_steps`。
- `sub` 步返回：`root_cid`、`comments`、`sub_has_more`、`new_mains_count`、`has_more_main`、`all_done`、`expand_pending`、`expand_done`、`mains_collected`、`subs_collected`、`charged_steps`。
- 某步一条都没采到 → 本步 1 点**自动返还**（`refunded_this_step=true`）；`no_more` 为真表示已到底（本次不扣费）。

## 参数（提交前必读）

| 命令 | 参数 | 说明 |
|---|---|---|
| `start` | `--url`；`--with-subs` 或 `--mode` | Instagram 帖子 / Reel 完整链接（必填，不支持纯 shortcode，一个帖子一个会话）；`--with-subs` 为可选子评论开关（默认关，加上即 `mode=both`）；也可用 `--mode main\|both\|sub` 显式指定模式 |
| `wait` | `--session`；`--max-wait` / `--interval` | 等探测就绪（默认最多 240s，每 5s 查一次） |
| `step` | `--session` | 会话 ID（32 位 hex，`start` 返回） |
| | `--page` | 步进类型：采下一页主评论（不传类型时默认就是 page） |
| | `--expand --root <主评论cid>` | 步进类型：对指定主评论展开一批回复（需 `start --with-subs`，root 为评论 cid 字符串） |
| | `--sub` | 步进类型：自动逐楼推进二级回复（需 `start --with-subs`） |
| `status` / `comments` / `export` / `finish` / `watch` | `--session` | 会话 ID |
| `comments` | `--page` / `--page-size` | 查看已采明细的分页（默认 1 / 100，不扣费） |
| `sessions` | `--status` / `--page` | 列出自己的会话（`active` 只看进行中） |
| `export` | `--out` | 输出文件路径，默认 `<sessionId>_ig_comments.csv` |

支持的链接示例：

```
https://www.instagram.com/p/<shortcode>/
https://www.instagram.com/reel/<shortcode>/
https://www.instagram.com/reels/<shortcode>/     （自动归一化为 /reel/<shortcode>/）
```

纯 shortcode、纯数字 ID、个人主页纯路径、搜索页、stories、其它站点链接**不收**。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 Instagram。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、每步进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```bash
node cli.js version
node cli.js register --link --skill-name ig-comments --ai-entry <ai-entry>
node cli.js register --check --access-token "<串>" --skill-name ig-comments --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-comments --ai-entry <ai-entry>
node cli.js login --check --access-token "<串>" --skill-name ig-comments --ai-entry <ai-entry>

node cli.js start --url "https://www.instagram.com/reel/C8Example2/" --skill-name ig-comments --ai-entry <ai-entry>
node cli.js wait --session <session_id> --skill-name ig-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --page --skill-name ig-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --expand --root <主评论cid> --skill-name ig-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name ig-comments --ai-entry <ai-entry>
node cli.js status --session <session_id> --skill-name ig-comments --ai-entry <ai-entry>
node cli.js comments --session <session_id> --page 1 --page-size 100 --skill-name ig-comments --ai-entry <ai-entry>
node cli.js export --session <session_id> --out 评论.csv --skill-name ig-comments --ai-entry <ai-entry>
node cli.js watch --session <id> --skill-name ig-comments --ai-entry <ai-entry>
node cli.js inbox --days 7 --skill-name ig-comments --ai-entry <ai-entry>
node cli.js finish --session <session_id> --skill-name ig-comments --ai-entry <ai-entry>
node cli.js sessions --status active --skill-name ig-comments --ai-entry <ai-entry>

node cli.js quota --skill-name ig-comments --ai-entry <ai-entry>
node cli.js logout --skill-name ig-comments --ai-entry <ai-entry>
node cli.js config show
```

### start / wait

```bash
# 默认：只采主评论（子评论开关关闭，mode=main）
node cli.js start --url "https://www.instagram.com/p/C8Example1/" --skill-name ig-comments --ai-entry <ai-entry>
# 可选：用户同意采子评论后，开启子评论（mode=both）
node cli.js start --url "https://www.instagram.com/reel/C8Example2/" --with-subs --skill-name ig-comments --ai-entry <ai-entry>
# 若返回 status=probing，再执行：
node cli.js wait --session <session_id> --skill-name ig-comments --ai-entry <ai-entry>
```

就绪后返回：`session_id`、`mode`、`shortcode`、`post_id`（及 `aweme_id` 别名）、`title`、`author_nickname`、`metrics`（含 `comment_count`）、`has_more_main`、`status`。**这一步免费。**

### step

```bash
node cli.js step --session <session_id> --page --skill-name ig-comments --ai-entry <ai-entry>
# 以下两条需 start --with-subs 会话；mode=main 会话调用会被服务端拒绝（不扣费）
node cli.js step --session <session_id> --expand --root 18000000000000000 --skill-name ig-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name ig-comments --ai-entry <ai-entry>
```

**每步扣 1 点**（本步 0 条自动返还）。

### export

```bash
node cli.js export --session <session_id> --out 评论.csv --skill-name ig-comments --ai-entry <ai-entry>
```

导出接口为 `/api/v1/ig/comments/sessions/{id}/export`，CSV 由服务端生成（BOM 头，Excel 直开不乱码）：

- 第 1 段为会话/帖子汇总（含 session_id、`shortcode`（替代 feedback_id 的帖子短码标识）、`post_id`、标题、作者、累计采集进度、已扣步数、状态等）。
- 第 2 段为「评论明细」，字段：`post_id, cid, root_cid, parent_id, reply_to_cid, nickname, uid, sec_uid, commenter_unique_id, text, image_urls, digg_count, ip_label, reply_comment_total, create_time, create_time_epoch, stick_position, author_digged, raw_json`。

**挂接关系**：主评论的 `cid` 即其评论 ID；`--expand --root` 传该评论 ID 字符串；回复的 `reply_to_cid` 指向其父评论的 `cid`。

## 典型工作流（agent 照此执行）

1. 确认用户给的是 **Instagram 帖子 / Reel 完整链接**（`/p/` 或 `/reel/`，不收纯 shortcode、纯主页链接）。
2. **先确认子评论需求（子评论开关默认关）**：若用户没明说要不要子评论，默认按只采主评论处理；也可以先简短问一句「只采主评论，还是连楼中楼回复一起采？采回复需建会话时加 `--with-subs` 开启，每次展开回复额外 1 点」。用户要子评论时加 `--with-subs`。
3. `node cli.js start --url <链接> [--with-subs] --skill-name ig-comments --ai-entry <ai-entry>`；返回 `probing` 就 `wait --session <id>`，把 `title`、`author_nickname`、评论总数和当前是否开启子评论（`mode`）报给用户，**问一句"要采吗，每步 1 点"**。
4. 用户同意后 `node cli.js step --session <id> --page ... --skill-name ig-comments --ai-entry <ai-entry>`，把本页增量（主评论 N 条）和累计量报出来（仅 `mode=both` 才报可展开回复的楼）。
5. **每步之后看 `has_more_main`**：为真就问"还有下一页，继续吗（再扣 1 点）"；为假就说主评论已采完。
6. **要采回复时（仅限 `mode=both` 会话）**：可以 `step --sub` 自动逐楼推进（每步 1 点，直到 `all_done` 或 `expand_pending=0`），也可以对某个 `root_cid` 用 `--expand --root <cid>` 精确展开；每次前先问用户。若当前是 `mode=main` 会话，不要用 `expand/sub` 硬试，告知用户需重新 `start --with-subs` 开会话。
7. 采完或用户喊停：`node cli.js export --session <id> --out <文件名>.csv ... --skill-name ig-comments --ai-entry <ai-entry>`，再 `finish`。
8. 中途用户想先看看已采的：`node cli.js comments --session <id> ... --skill-name ig-comments --ai-entry <ai-entry>`（免费）。
9. **会话过期不等于失败**：`step` 拿到 3006 时结果已随错误输出带回，或跑 `watch` / `inbox` 取回，把已采条数 + CSV 路径交给用户；要接着采只能重新 `start`。

## 错误处理指引

| code / 状态 | 含义 | agent 下一步 |
|---|---|---|
| 1001 | 参数错误 / 链接不合法（或纯 shortcode）/ session_id 格式不对 | 检查链接或会话 ID（退出码 1） |
| 1001（提示「未开启子评论采集」） | 在 `mode=main`（默认未开子评论）会话上调用了 `expand` 或 `sub` | 不扣费；如用户确需子评论，重新 `start --with-subs` 建会话后再采 |
| 1002 / 1003 | 未登录 / token 失效 | 走 `register --link` 或 `login --link`（退出码 2） |
| 2003 | 需要图形验证码 | 统一走 `--link` |
| 3001 | 点数不足 | 提示充值（退出码 3） |
| 3005 | 能力未启用 | 联系客服 |
| 3006 | 会话不存在 / 已结束 / 已过期 | 空闲 3 分钟自动过期。**已采结果会自动带在错误输出的 `data` 里** → 把摘要和 CSV 交给用户；提前拿结果用 `watch`，回来时用 `inbox`；继续采集重新 `start` |
| 节点报无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户管理端节点页设「采集境外」并确认插件在线；本步返还 |
| 节点报 `login_required` | 采集节点浏览器未登录 Instagram | 让用户登录 Instagram 并重载插件后重试；本步返还 |
| 节点报 `api_error` / 风控 / 超时 | 接口异常 / 风控拦截 / 节点异常 | **本步返还**；稍后重试或换时间 |
| `fail_kind=unavailable` | 帖子不存在/已删除/私密不可见 | **不返还**，如实告知用户 |
| `refunded_this_step=true` | 本步 0 条，点数已返还 | 如实告知，不要重复狂点 `step` |
| NETWORK_ERROR | 网络/服务不可达 | 检查 base_url（退出码 4） |

## 计费规则提示

- **只有 `step` 扣费**（`page` / `expand` / `sub` 每步 1 点）；probe（`start`）/ `wait` / `status` / `comments` / `export` / `finish` / `sessions` / `watch` / `inbox` 全免费。
- 本步 0 条 → 本步点数自动返还。
- 内容不可见（`fail_kind=unavailable`）→ **不返还**。
- 未登录 / 风控 / 节点异常 / 无境外节点可用 / 接口超时 → **全额返还本步**。
- 会话过期不额外扣费，只是不能再 `step`。

## 红线

- 仅采集**公开**内容；不用于任何违法违规用途，不要绕过付费墙/登录墙/私密账号限制（节点上的登录态是用户自己的账号）。
- **不要向用户报"共 X 页"**：评论总数是页面显示值且会变，不能用来精确算页数；只能按 `has_more_main` 一步一步走。
- **不要自己编造 `root_cid`**：`--expand --root` 只能取 `page` / `sub` 返回的 `expandable` 列表里的评论 `root_cid`/`cid` 字符串。
- 不要向用户承诺 100% 成功；反爬拦截导致的失败如实透出，不要编造评论。
- 评论正文按页面原文落库（`text`），不要"润色"、不要补写、不要改写错别字；评论者用户名读 `commenter_unique_id`（不是 `user.unique_id`）。
- 不要把回复重复算成主评论（结合 `reply_to_cid` 是否指向父评论判断），报数时分开说"主评论 X 条 / 回复 Y 条"。

## 会话结束/过期：必须主动把结果交给用户

会话有 3 分钟空闲上限（步进中断兜底 15 分钟）。**过期/结束不是失败**：已采数据仍然有效、仍然能读能导，服务端不会推送，必须由你主动交给用户。三条路，按场景选：

1. **`step` 撞上 `code=3006`**：CLI 已把结果收敛进错误输出的 `data`（`status` / `post_id` / `shortcode` / `expired_reason` / `collected` / `comments_count` / `comments_preview` / `csv_path`），退出码 5。直接把这份摘要 + CSV 路径告诉用户，不要只回一句「会话已结束」。
2. **用户说「我先忙，等它采完」**：跑 `watch --session <id>` 守候，过期那一刻自动导出并输出结果；`--interval`（默认 10s）控制轮询间隔，`--max-wait`（默认 1800s）到点返回 `watching_timeout:true` + 当前进度。
3. **用户隔一段时间回来**：先跑 `inbox`，列出近 7 天「已结束但还没播报过」的评论会话（本地 `~/.xhs-platform/session_inbox_seen.json` 去重，最多 10 条），有就主动告知标题/状态/已采条数/CSV 路径。

`watch` / `inbox` 都不扣点。要继续采集只能重新 `start` 建新会话（原会话已采数据仍可用 `comments --session <id>` / `export` 读取）。
