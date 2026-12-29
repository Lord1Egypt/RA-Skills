---
name: tw-comments
slug: tw-comments
displayName: X/Twitter 推文回复采集（会话制）
version: 1.0.0
description: X/Twitter（Twitter）推文回复/评论采集工具（分步会话）。当用户需要采集 X/Twitter 推文下的回复——回复者昵称/用户名/用户 ID/是否认证/头像、回复正文、点赞/回复/转推/引用/收藏/浏览数、发布时间、楼中楼子回复，导出回复 CSV（Excel 直开），或提到"X评论/推特评论/Twitter回复采集/推特舆情/这条推文下面大家在说什么"时使用本 skill。走浏览器插件端采集（需采集节点已登录 X/Twitter 且被管理端设为「采集境外/境外专属」）。分步会话制：start 建会话（免费探测推文标题、作者、回复总数、点赞、浏览），之后按步采集：page 采主回复、expand 对指定主回复展开子回复、sub 自动逐楼推进子回复，★每步 1 点数、本步 0 条自动返还；每步实时返回增量结果，由 AI 询问用户是否继续（注册送 10 点）。适合推文内容舆情分析、评论区观点提炼、竞品口碑调研。
---

# X/Twitter 推文回复采集 Skill（tw-comments，会话制）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tw-comments` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tw-comments --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI，供 AI agent 调用：**分步会话制**采集 X/Twitter 推文回复。先 `start`（免费探测标题/作者/回复总数，立即返回 status=probing，用 `wait` 等就绪），再按步采回复 —— 每一步返回增量结果，由 agent 决定是否继续。全部回复可导出 CSV（BOM 头，Excel 直开不乱码）。

- **能采什么**：一级回复（主回复）与二级子回复（楼中楼）。字段：回复 ID（`cid`，即回复的 tweet_id）、所属推文 ID（`tweet_id`，会话根推文）、主回复 ID（`root_cid`）、父回复 ID（`parent_id`）、回复者昵称（`author`）/用户名（`author_screen_name`）/用户 ID（`author_user_id`）/是否认证（`author_verified`）、头像（`avatar`）、**回复正文**（`content` 纯文本）、发布时间（`tweet_created_at`）、点赞/回复/转推/引用/收藏/浏览数（`like_count` / `reply_count` / `retweet_count` / `quote_count` / `bookmark_count` / `view_count`）、回复链接（`url`）。
- **★ 每步 1 点数**：`page`（主回复翻页）、`expand`（对指定主回复展开一批子回复）、`sub`（自动逐楼推进子回复，顺带加载新主回复），每次实际派发节点扣 1 点；本步 0 条自动返还；`no_more` 时免费。
- **★ 回复总数仅供参考**：`metrics.comment_count` 是推文的回复数（页面显示值），不能用来精确估算页数；翻页只看 `has_more_main`，展开进度看 `expand_pending` / `expand_done` / `sub_has_more`。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 X/Twitter。节点未登录/接口异常会明确报错并**返还本步点数**。
- **不支持**：用户主页、搜索结果页、趋势页、其它站点链接；`start` 时直接报错、不扣费。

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
- **AI agent / 非交互环境**（管道、重定向、AI IDE 内）：CLI 不阻塞等待，stdout JSON 的 `message`（主动执行 `pay` 命令时是返回的 `qr_markdown` / `qr_image` / `qr_file` 字段）里会直接携带二维码图片（Markdown 图片语法，data URI）与本地二维码文件路径。**AI 必须把二维码直接渲染在对话里给用户看**：原样输出 message 中的 Markdown 图片（`![充值二维码](data:image/...)`），用户在 AI 工具对话界面里即可看到二维码并扫码；若界面无法渲染 data URI 图片，把 message 里的本地二维码文件路径交给用户打开，或给充值页地址 `{服务地址}/recharge.html`。付款后点数自动到账，重跑原命令即可。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name tw-comments --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **每步 1 点数 = 0.1 元**（`page` 一批主回复 / `expand` 一次展开 / `sub` 一轮逐楼推进）。
- 用 `start` 探测、`wait`、`status`、`comments`、`export`、`finish`、`sessions` **都不扣费**。
- 注册即送 **10 免费点数** = 10 步。
- 充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## 分步采集流程（核心）

```
start --url <推文链接>       免费：建会话，立即返回 status=probing，探测在后台进行
wait --session <id>          免费：等探测就绪（probing → active），返回标题/作者/回复总数
  ↓  （把标题/作者/回复总数报给用户，问要不要采）
step --session <id> --page   扣 1 点：采下一批主回复（内嵌已加载子回复）
  ↓  （报本页增量 + 累计量 + 可展开子回复列表；继续前先问用户）
step --session <id> --expand --root <主回复cid>   扣 1 点：对某楼展开一批子回复
step --session <id> --sub    扣 1 点：自动逐楼推进子回复，顺带加载新主回复
  ↓
comments --session <id>      免费：拉本会话已累计的回复明细（分页查看）
export --session <id>        免费：导出累计回复 CSV
finish --session <id>        主动结束（空闲 3 分钟也会自动过期，不额外扣费）
```

- 一个会话只对应**一条推文**。要多条推文请分别 `start`。
- 会话空闲 **3 分钟**自动过期，过期后不能再 `step`，已采到的回复仍在（可继续 `comments` / `export`）。
- `page` 步返回：`page_no`、`comments`、`has_more_main`、`expandable`（可展开楼列表：`root_cid` / `sub_count` / `subs_collected` / `has_more`）、`mains_collected`、`subs_collected`、`charged_steps`、`refunded_this_step`。
- `expand` 步返回：`root_cid`、`comments`、`sub_has_more`、`subs_collected_for_root`、`subs_remaining_estimate`、`charged_steps`。
- `sub` 步返回：`root_cid`、`comments`、`sub_has_more`、`new_mains_count`、`has_more_main`、`all_done`、`expand_pending`、`expand_done`、`mains_collected`、`subs_collected`、`charged_steps`。
- 某步一条都没采到 → 本步 1 点**自动返还**（`refunded_this_step=true`）；`no_more` 为真表示已到底（本次不扣费）。

## 参数（提交前必读）

| 命令 | 参数 | 说明 |
|---|---|---|
| `start` | `--url` | 推文链接或裸数字 tweet_id（必填，一条推文一个会话） |
| `wait` | `--session`；`--max-wait` / `--interval` | 等探测就绪（默认最多 240s，每 5s 查一次） |
| `step` | `--session` | 会话 ID（32 位 hex，`start` 返回） |
| | `--page` | 步进类型：采下一批主回复（不传类型时默认就是 page） |
| | `--expand --root <主回复cid>` | 步进类型：对指定主回复展开一批子回复 |
| | `--sub` | 步进类型：自动逐楼推进子回复 |
| `status` / `comments` / `export` / `finish` / `watch` | `--session` | 会话 ID |
| `comments` | `--page` / `--page-size` | 查看已采明细的分页（默认 1 / 100，不扣费） |
| `sessions` | `--status` / `--page` | 列出自己的会话（`active` 只看进行中） |
| `export` | `--out` | 输出文件路径，默认 `<session_id>_tw_comments.csv` |

支持的链接示例：

```
https://x.com/elonmusk/status/1234567890123456789
https://twitter.com/elonmusk/status/1234567890123456789
https://mobile.twitter.com/elonmusk/status/1234567890123456789
https://x.com/i/web/status/1234567890123456789
1234567890123456789                  （裸数字推文 ID）
```

用户主页、搜索页、趋势页、其它站点链接**不收**。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 X/Twitter。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、每步进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```bash
node cli.js version
node cli.js register --link --skill-name tw-comments --ai-entry <ai-entry>
node cli.js register --check --access-token "<串>" --skill-name tw-comments --ai-entry <ai-entry>
node cli.js login --link --skill-name tw-comments --ai-entry <ai-entry>
node cli.js login --check --access-token "<串>" --skill-name tw-comments --ai-entry <ai-entry>

node cli.js start --url "https://x.com/elonmusk/status/1234567890123456789" --skill-name tw-comments --ai-entry <ai-entry>
node cli.js wait --session <session_id> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --page --skill-name tw-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --expand --root <主回复cid> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name tw-comments --ai-entry <ai-entry>
node cli.js status --session <session_id> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js comments --session <session_id> --page 1 --page-size 100 --skill-name tw-comments --ai-entry <ai-entry>
node cli.js export --session <session_id> --out 回复.csv --skill-name tw-comments --ai-entry <ai-entry>
node cli.js watch --session <id> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js inbox --days 7 --skill-name tw-comments --ai-entry <ai-entry>
node cli.js finish --session <session_id> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js sessions --status active --skill-name tw-comments --ai-entry <ai-entry>

node cli.js quota --skill-name tw-comments --ai-entry <ai-entry>
node cli.js logout --skill-name tw-comments --ai-entry <ai-entry>
node cli.js config show
```

### start / wait

```bash
node cli.js start --url "https://x.com/elonmusk/status/1234567890123456789" --skill-name tw-comments --ai-entry <ai-entry>
# 若返回 status=probing，再执行：
node cli.js wait --session <session_id> --skill-name tw-comments --ai-entry <ai-entry>
```

就绪后返回：`session_id`、`tweet_id`、`tweet_url`、`title`、`author_nickname`、`author_screen_name`、`author_user_id`、`metrics`（`comment_count` 回复数 / `digg_count` 点赞数 / `view_count` 浏览数 / `views_text`）、`has_more_main`、`status`。**这一步免费。**

### step

```bash
node cli.js step --session <session_id> --page --skill-name tw-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --expand --root <主回复cid> --skill-name tw-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name tw-comments --ai-entry <ai-entry>
```

**每步扣 1 点**（0 条自动返还）。

### export

```bash
node cli.js export --session <session_id> --out 回复.csv --skill-name tw-comments --ai-entry <ai-entry>
```

CSV 结构：

- 第 1 段「X/Twitter推文汇总」：`session_id,tweet_id,title,comment_total,author_name,pages_collected,mains_collected,subs_collected,charged_steps,status`
- 空一行
- 第 2 段「回复明细」：`tweet_id,cid,root_cid,parent_id,author,author_screen_name,author_user_id,author_verified,avatar,content,tweet_created_at,like_count,reply_count,retweet_count,quote_count,bookmark_count,view_count,url`

BOM 头，Excel 直开不乱码。**挂接关系**：主回复 `root_cid = cid`、`parent_id = '0'`；子回复 `cid` 是回复的 tweet_id、`root_cid` 指向所在主回复的 tweet_id、`parent_id` 为被回复的 tweet_id（`in_reply_to_status_id`）。

## 典型工作流（agent 照此执行）

1. 确认用户给的是 **X/Twitter 推文链接**（x.com / twitter.com / i/web / 裸数字 ID）；用户主页、搜索页直接说明不支持。
2. `node cli.js start --url <链接> --skill-name tw-comments --ai-entry <ai-entry>`；返回 `probing` 就 `wait --session <id>`，把 `title`、`author_nickname`（@用户名）、回复总数报给用户，**问一句"要采吗，每步 1 点"**。
3. 用户同意后 `node cli.js step --session <id> --page ... --skill-name tw-comments --ai-entry <ai-entry>`，把本批增量（主回复 N 条）和累计量、可展开子回复的楼报出来。
4. **每步之后看 `has_more_main`**：为真就问"还有更多主回复，继续吗（再扣 1 点）"；为假就说主回复已加载完。
5. **要采子回复时**：可以 `step --sub` 自动逐楼推进（每步 1 点，直到 `all_done` 或 `expand_pending=0`），也可以对某个 `root_cid` 用 `--expand --root <cid>` 精确展开；每次前先问用户。
6. 采完或用户喊停：`node cli.js export --session <id> --out <文件名>.csv --skill-name tw-comments --ai-entry <ai-entry>`，再 `finish`。
7. 中途用户想先看看已采的：`node cli.js comments --session <id> ... --skill-name tw-comments --ai-entry <ai-entry>`（免费）。
8. **会话过期不等于失败**：`step` 拿到 3006 时结果已随错误输出带回，或跑 `watch` / `inbox` 取回，把已采条数 + CSV 路径交给用户；要接着采只能重新 `start`。

## 错误处理指引

| code / 状态 | 含义 | agent 下一步 |
|---|---|---|
| 1001 | 参数错误 / 链接不合法 / session_id 格式不对 | 检查链接或会话 ID（退出码 1） |
| 1002 / 1003 | 未登录 / token 失效 | 走 `register --link` 或 `login --link`（退出码 2） |
| 2003 | 需要图形验证码 | 统一走 `--link` |
| 3001 | 点数不足 | 提示充值（退出码 3） |
| 3005 | 能力未启用 | 联系客服 |
| 3006 | 会话不存在 / 已结束 / 已过期 | 空闲 3 分钟自动过期。**已采结果会自动带在错误输出的 `data` 里** → 把摘要和 CSV 交给用户；提前拿结果用 `watch`，回来时用 `inbox`；继续采集重新 `start` |
| 节点报无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户管理端节点页设「采集境外」并确认插件在线；本步返还 |
| 节点报 `login_required` | 采集节点浏览器未登录 X/Twitter | 让用户登录 X/Twitter 并重载插件后重试；本步返还 |
| 节点报 `api_error` / 超时 | 接口异常 / 风控 / 抓取超时 | **本步返还**；稍后重试或换时间 |
| `fail_kind=unavailable` | 推文不存在/已删除/受保护/回复关闭 | **不返还**，如实告知用户 |
| `refunded_this_step=true` | 本步 0 条，点数已返还 | 如实告知，不要重复狂点 `step` |
| NETWORK_ERROR | 网络/服务不可达 | 检查 base_url（退出码 4） |

## 计费规则提示

- **只有 `step` 扣费**，每步 1 点；`start` / `wait` / `status` / `comments` / `export` / `finish` / `sessions` / `watch` / `inbox` 全免费。
- 本步 0 条 → 本步点数自动返还。
- 推文不存在/已删除/受保护/不可见（业务侧失败）→ **不返还**。
- 节点未登录 / 无境外节点可用 / 接口异常 / 超时 → **全额返还本步**。
- 会话过期不额外扣费，只是不能再 `step`。

## 红线

- 仅采集**公开**内容；不用于任何违法违规用途，不要绕过付费墙/登录墙（节点上的登录态是用户自己的账号）。
- **不要向用户报"共 X 页"**：回复总数是页面显示值且会变，不能用来精确算页数；只能按 `has_more_main` 一步一步走。
- **不要自己编造 `root_cid`**：`--expand --root` 只能取 `page` / `sub` 返回的 `expandable` 列表里的值。
- 不要向用户承诺 100% 成功；反爬拦截导致的失败如实透出，不要编造回复。
- 回复正文按页面原文落库，不要"润色"、不要补写、不要改写错别字。
- 不要把子回复重复算成主回复（`root_cid = cid` 才是主回复），报数时分开说"主回复 X 条 / 子回复 Y 条"。

## 会话结束/过期：必须主动把结果交给用户

会话有 3 分钟空闲上限（步进中断兜底 15 分钟）。**过期/结束不是失败**：已采数据仍然有效、仍然能读能导，服务端不会推送，必须由你主动交给用户。三条路，按场景选：

1. **`step` 撞上 `code=3006`**：CLI 已把结果收敛进错误输出的 `data`（`status` / `expired_reason` / `collected` / `comments_count` / `comments_preview` / `csv_path`），退出码 5。直接把这份摘要 + CSV 路径告诉用户，不要只回一句「会话已结束」。
2. **用户说「我先忙，等它采完」**：跑 `watch --session <id>` 守候，过期那一刻自动导出并输出结果；`--interval`（默认 10s）控制轮询间隔，`--max-wait`（默认 1800s）到点返回 `watching_timeout:true` + 当前进度。
3. **用户隔一段时间回来**：先跑 `inbox`，列出近 7 天「已结束但还没播报过」的回复会话（本地 `~/.xhs-platform/session_inbox_seen.json` 去重，最多 10 条），有就主动告知标题/状态/已采条数/CSV 路径。

`watch` / `inbox` 都不扣点。要继续采集只能重新 `start` 建新会话（原会话已采数据仍可用 `comments --session <id>` / `export` 读取）。网页端也可在 `/tw-comment-sessions.html` 操作同一会话。
