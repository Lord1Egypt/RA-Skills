---
name: rd-comments
slug: rd-comments
displayName: Reddit 帖子评论采集（会话制）
version: 1.1.1
description: Reddit 帖子评论与楼中楼回复分步会话采集工具。当用户需要采集 Reddit 帖子下的主评论和回复——评论者用户名/ID、正文、评论图片、score（digg_count）、回复数、层级 depth、root_cid 与 reply_to_cid 树关系、Unix 时间戳，导出评论 CSV（Excel 直开），或提到“Reddit评论/reddit评论区/Reddit楼中楼回复采集”时使用本 skill。走浏览器插件端采集（插件 v1.38.0+，需采集节点已登录 Reddit 且设为「采集境外/境外专属」）。probe 免费，每步 1 点、0 条返还；每步返回增量结果，由 AI 询问用户是否继续。
---

# Reddit 帖子评论采集（会话制） Skill（rd-comments）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name rd-comments` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name rd-comments --ai-entry claude-code`。

封装平台后端（`/api/v1`）的分步会话 CLI，能力名 `rd_comments`，会话端点前缀 `/api/v1/rd/comments/sessions`，插件会话 `session_kind="rd_comments"`（网关 `session_step`，无 `rd_comments_task`）。先 `start`（免费探测标题/作者/评论总数，立即返回 `status=probing`），用 `wait` 等 `active`，再按步调 `step`。

- **步进与计费**：`probe` 免费；`page`（主评论翻页）、`expand --root <主评论cid>`（展开指定楼回复，需 `mode=both`）、`sub`（自动推进回复并补主楼，需 `mode=both`/`sub`）每步扣 1 点，**本步 0 条自动返还**。会话空闲租约 180 秒（插件本地 5 分钟空闲关 tab，重开时服务端按 `resume_pages` / `expand_known` / `expand_todo` 自动快进恢复）。
- **mode 与内嵌回复规则（重要）**：
  - `mode=main`（默认）：不主动执行 `expand`/`sub`，只翻 `page` 主评论。Reddit 插件会把主楼 `sub_comments` 中已加载的回复一并交付并**标记为已上报**，服务端**必须将这些内嵌回复一并落库计入**，不会丢弃。
  - `mode=both`（`--with-subs`）：允许 `expand` 与 `sub` 逐楼展开剩余回复；开启前请告知用户每次展开/推进额外扣 1 点（0 条返还）。
  - 展开/回复步瞬时失败（HTTP 500/超时，插件外层 `fail_kind=""`）按现有会话框架退本步并结束会话（退点保护）；业务不可见外层 `status="failed"` + `fail_kind="unavailable"` 不退款结束会话；服务端 `finish` 时下发 `action:"end"` 关插件 tab 且不等回调。
- **评论字段（CSV 平铺列，落表 `rd_comments`）**：`post_id`、`cid`（无 `t1_`）、`root_cid`（所属主楼）、`parent_id`、`reply_to_cid`（**主楼与一级回复均为 `""`**，二级及更深为直接父评论 `cid`）、`depth`（0=主楼）、`nickname`、`uid`（`t2_...`）、`sec_uid`、`commenter_unique_id`、`text`、`image_urls`、`digg_count`（整数 score）、`ip_label`（恒 `""`）、`reply_comment_total`、`create_time`（格式化时间）/`create_time_epoch`、`stick_position`、`author_digged`、以及 1.38.0 新增的 `comment_permalink`、`award_count`、`author_flair`、`is_op`（楼主标）、`is_mod`（版主标）、`is_admin`、`distinguished`、`is_bot`、`avatar_url`（共 23 键，`raw_json` 存完整原对象）。按 `(session_id, cid)` 与 `(user_id, post_id, cid)` 幂等去重。
- **已知边界**：部分帖主楼续页只剩外部链接（`more-comments-permalink`）时插件不跳离当前页并回 `has_more_main=false`（若评论总数远大于已采主楼数属该边界）；不展开「Continue this thread」深链。URL 路径 slug 含小写 `login`/`passport` 的帖子可能触发插件通用会话登录误判，建议避开或用 `resume` 恢复 `rd`。
- **节点要求**：扩展 1.38.0 已重载并刷新 Reddit 页面，节点 `features` 含 `rd_comments`、浏览器登录 Reddit 且设为「境外专属」。

## CLI 用法

```bash
node cli.js start --url "https://www.reddit.com/r/OpenAI/comments/1abc123/slug/" --with-subs --skill-name rd-comments --ai-entry claude-code
node cli.js wait --session <session_id> --skill-name rd-comments --ai-entry claude-code
node cli.js step --session <session_id> --page --skill-name rd-comments --ai-entry claude-code
node cli.js step --session <session_id> --expand --root <root_cid> --skill-name rd-comments --ai-entry claude-code
node cli.js step --session <session_id> --sub --skill-name rd-comments --ai-entry claude-code
node cli.js comments --session <session_id> --page 1 --skill-name rd-comments --ai-entry claude-code
node cli.js export --session <session_id> --out rd_comments.csv --skill-name rd-comments --ai-entry claude-code
node cli.js finish --session <session_id> --skill-name rd-comments --ai-entry claude-code
```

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name rd-comments --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

- `rd_comments`（会话）：`start`（probe 探测）**免费**；`step`（`--page` / `--expand` / `--sub`）**每次 1 点数**（unit=`step`，`price=1`），本步采到 0 条自动返还本步。`status` / `comments` / `export` / `finish` 均免费。
## 收费价格

- **点数换算：0.1 元 = 1 点数**，注册即送 **10 免费点数**。

## 通用前置与输出规约

- **Node.js ≥ 18**（内置 fetch，零 npm 依赖）。
- 首次使用先 `register --link` 或 `login --link` 获取 token；配置文件默认 `~/.xhs-platform/config.json`（与其它平台 skill 共用），可用环境变量 `XHS_CONFIG_PATH` 覆盖，或单次传 `--base-url` / `--token`。
- 后端默认 `https://st.aidata366.com`；本地联调传 `--base-url http://127.0.0.1:8084`。
- **采集节点要求**：插件 ≥1.38.0 已重载并刷新 Reddit 页面，节点 `features` 含对应 `rd_*` 能力、浏览器已登录 Reddit，且在管理端设为「采集境外 / 境外专属」（Reddit 任务只派给境外专属节点）。
- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；交互提示走 stderr。退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 不要把 token 写进日志或聊天记录；`description` 可能很长，不要整段塞进聊天，按用户要求摘录或给 CSV 文件。

## 通用错误处理

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / `PARAM_ERROR` | 参数不合法（未提交、不扣费） | 按提示修正参数 |
| `1002` | 未登录 / token 失效 | 执行 `login --link` 重新登录 |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值（见上方自动充值说明） |
| 任务/会话失败 + 无可用节点 | 没有在线且设为「境外专属」的节点 | 确认插件在线且节点已设为境外专属；超时全额返还 |
| 任务/会话失败 + 未登录 / 风控 | 采集节点浏览器未登录 Reddit 或触发风控 | 让用户在节点浏览器登录/通过验证后重试；平台只会暂停 `rd` |
| `fail_kind=unavailable` | 帖子/主页不存在、已删除、私密或封禁 | 如实告知用户（业务不可见，整单不返还；会话结束不退本步） |
| `api_error` / HTTP 429·5xx | Reddit 接口异常或首响超时 | 服务端全额返还，稍后重试 |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查 `--base-url` 与服务是否在线 |

## 会话参数与 mode

- `start --url <帖子链接或 ID>`（支持 `/comments/<id>/`、`redd.it/<id>`、纯 ID；不支持主页/搜索页）。
- 可选 `--sort best|top|new|controversial|old|qa`（兼容别名 `confidence`→`best`、`q&a`→`qa`）：存会话并在非 probe 步携带；首步页面若未对齐排序，插件跳转到 `?sort=<目标>` 并可能触发消息通道断开，服务端会自动换新 `dispatch_id` 原地重试本步（最多 2 次，不重复扣费、不结束会话）；对齐后不再跳转。
- 默认 `--mode main`（只主动翻主评论 `step --page`；**注意**主楼首次返回内嵌的预览回复已被插件标为已交付，服务端会一并落库返回，属正常现象）。`--with-subs` 或 `--mode both` 开启回复展开（允许 `expand` 与 `sub`）；`--mode sub` 仅允许 `sub` 步进。
- 建会话为非阻塞（返回 `probing`），随后执行 `wait --session <id>` 等 `active`；`finish` 主动释放节点（空闲约 3 分钟也会自动过期回收）。

## 命令清单与推荐流程

```bash
node cli.js start --url "https://www.reddit.com/comments/1abc23/" --skill-name rd-comments --ai-entry <ai-entry>
node cli.js wait --session <sid> --skill-name rd-comments --ai-entry <ai-entry>
node cli.js step --session <sid> --page --skill-name rd-comments --ai-entry <ai-entry>
node cli.js status --session <sid> --skill-name rd-comments --ai-entry <ai-entry>
node cli.js comments --session <sid> --page 1 --page-size 50 --skill-name rd-comments --ai-entry <ai-entry>
node cli.js export --session <sid> --out rd_comments.csv --skill-name rd-comments --ai-entry <ai-entry>
node cli.js finish --session <sid> --skill-name rd-comments --ai-entry <ai-entry>
# 开启回复后（--mode both）：
node cli.js step --session <sid> --expand --root <root_cid> --skill-name rd-comments --ai-entry <ai-entry>
node cli.js step --session <sid> --sub --skill-name rd-comments --ai-entry <ai-entry>
```

## 结果字段与计费注意

- 评论字段：`cid`、`root_cid`、`parent_id`（主楼为 `"0"`）、`reply_to_cid`、`depth`、`text`（或清洗列）、`nickname`/`uid`/`sec_uid`、`digg_count`（int）、`create_time`、`reply_comment_total`、`image_urls` 等。
- 每次调用 `step` 前确认会话 `status=active` 且余额充足；`expand`/`sub` 的 `root` 取自 `page` 返回的 `expandable` 列表（键 `root_cid`，无 `t1_` 前缀）。
- 部分帖主楼续页只剩外部 `more-comments-permalink` 链接时插件回 `has_more_main=false`，属插件已知边界，如实告知用户即可。
