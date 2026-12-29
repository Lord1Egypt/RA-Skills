---
name: yt-collect
slug: yt-collect
displayName: YouTube 视频详情采集
version: 1.0.0
description: YouTube 视频详情采集工具。当用户给出具体 YouTube 视频链接（youtube.com/watch?v=、youtu.be、shorts、live 或裸 11 位视频 ID），需要采集视频标题、描述、频道/频道 ID、时长、播放量/点赞数/评论数、发布日期、关键词标签、播放可用性、封面、字幕列表，导出 CSV（Excel 直开），或提到"YouTube视频详情/采集YouTube视频/油管视频信息/YouTube视频标题描述"时使用本 skill。走浏览器插件端采集（需采集节点已登录 YouTube 且被管理端设为「采集境外/境外专属」）。**1 条链接 = 1 点数；视频不存在/已删除/不可见不返还，节点异常全额返还（注册送 10 点）。**
---

# YouTube 视频详情 Skill（yt-collect）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name yt-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name yt-collect --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 YouTube 视频链接（可批量，单次最多 20 条）→ 派发给已登录 YouTube 且设为境外专属的采集节点（插件端 `sites/youtube.js`）→ 导出 CSV（Excel 直开）。

- **能采什么**：视频 ID、规范链接、标题、描述、频道名/频道 ID、时长（秒/毫秒）、播放量、发布日期、上传日期、关键词标签、是否私享/不公开、播放可用性状态与原因、封面图、点赞数/文本、评论数/文本、频道订阅数文本、字幕语言列表（`captions_json`）。
- **省心机制**：1 条链接 = 1 点、视频不可见不返还、节点异常全额返还、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 YouTube；没有可用境外节点时任务排队，超时后全额返还。
- **不支持**：频道主页、频道作品列表（用 `yt-channel`）、关键词搜索（用 `yt-search`）、评论（用 `yt-comments`）、播放列表链接；提交前就报错、不扣费。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name yt-collect --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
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
| `--url` | 视频链接或 11 位视频 ID，**可重复传多次**（单次最多 20 条） | — |
| `--file` | 名单文件路径，每行一个链接/ID（`#` 开头视为注释），可与 `--url` 混用 | — |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 单次上限 **20 条**，超了直接报错（不扣费），请拆批。
- 同一视频（watch / youtu.be / shorts / 裸 ID）会**自动归一化并去重**，只扣一次。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`（与其它平台 skill 共用账号体系），可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页把该节点设为「采集境外」并保持插件在线，浏览器已登录 YouTube。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name yt-collect --ai-entry <ai-entry>
node cli.js login --link --skill-name yt-collect --ai-entry <ai-entry>
node cli.js submit --url <视频链接> [--url <链接> ...] [--file 名单.txt] [--wait] --skill-name yt-collect --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name yt-collect --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out yt_collect.csv] --skill-name yt-collect --ai-entry <ai-entry>
node cli.js quota --skill-name yt-collect --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --url https://www.youtube.com/watch?v=dQw4w9WgXcQ --skill-name yt-collect --ai-entry <ai-entry>

# 批量（单次最多 20 条），并等待完成
node cli.js submit --url https://youtu.be/dQw4w9WgXcQ --url dQw4w9WgXcQ --wait --skill-name yt-collect --ai-entry <ai-entry>

# 从名单文件读（每行一个，可混用 --url）
node cli.js submit --file 视频名单.txt --wait --skill-name yt-collect --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 视频详情.csv --skill-name yt-collect --ai-entry <ai-entry>
```

CSV 两段：`# 任务汇总`（`client_id,video_id,url,title,status,collected_count,settle_charged,refunded_diff,fail_reason`）+ `# YouTube视频详情明细`（`video_id,input_url,url,title,description,channel,channel_id,length_seconds,duration_ms,view_count,publish_date,upload_date,keywords,is_private,is_unlisted,playability_status,playability_reason,thumbnail,like_count,likes_text,views_text,comment_count,comments_text,channel_subscribers_text,captions_count,captions_json,raw_json,fetched_at`）。

## 支持的链接

```
https://www.youtube.com/watch?v=dQw4w9WgXcQ   （含 &t= 等参数）
https://youtu.be/dQw4w9WgXcQ
https://www.youtube.com/shorts/dQw4w9WgXcQ
https://www.youtube.com/live/dQw4w9WgXcQ
dQw4w9WgXcQ                                   （裸 11 位视频 ID）
```

频道页、搜索结果、播放列表、其它站点链接一律拒绝，**提交前就报错、不扣费**。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name yt-collect --ai-entry <ai-entry>`，报 `1002` 就先 `login --link`。
2. **先单条试水**：`submit --url <一个视频> --wait`，检查 `title` / `channel` / `view_count` 是否正常。
3. **确认后批量**：同一批（≤20 条）用多个 `--url` 或 `--file` 提交。
4. **导出**：`export <task_id> --wait --out 视频详情.csv`。
5. **汇报**：说清成功几条、失败几条（哪条视频不可见）、实收多少点。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / `PARAM_ERROR` | 链接不是 YouTube 视频、超过 20 条 | 按提示换链接或拆批；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户在管理端节点页设「采集境外」并确认插件在线；超时全额返还 |
| 任务 `failed` + 未登录 | 采集节点浏览器没登录 YouTube | 让用户登录 YouTube 后重提；全额返还 |
| 任务 `failed` + `fail_kind=unavailable` | 视频不存在 / 已删除 / 私享 / 地区受限 | 如实告知用户，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 `config show` 里的 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` 重新登录 |
| `3001` | 点数不足 | 告知用户余额与本次所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 条链接 = 1 点数**（0.1 元），实采恒 1 条，无差值可退。
- 视频不存在 / 已删除 / 私享（`fail_kind=unavailable`）→ **不返还**。
- 节点未登录、境外节点缺失、接口异常、超时 → **全额返还**。

## 红线

- **不要替用户改链接**：贴成频道页/播放列表时直接报错，不要猜视频 ID。
- **不要承诺「一定能采到」**：视频可能已删除/私享/地区受限，这类不返还点数。
- **不要用本 skill 采频道列表、搜索或评论**：分别用 `yt-channel`、`yt-search`、`yt-comments`。
- **不要把 `description` 整段塞进聊天**：可能很长，按用户要求摘录或给文件。
- **不要把 token 写进日志或聊天记录**。
