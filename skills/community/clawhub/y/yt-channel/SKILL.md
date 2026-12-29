---
name: yt-channel
slug: yt-channel
displayName: YouTube 频道作品采集
version: 1.0.0
description: YouTube 频道作品采集工具。当用户给出 YouTube 频道链接（youtube.com/@handle、/channel/UC...、/c/<name>、/user/<name> 或裸 UC 频道 ID），需要采集频道信息（频道 ID/名称/简介/订阅者）及指定标签页（视频 Videos / Shorts / 帖子 Posts）的作品列表（视频 ID、标题、播放量、发布时间、时长、封面、链接），导出 CSV（Excel 直开），或提到"YouTube频道/频道作品/UP主视频列表/油管频道采集"时使用本 skill。走浏览器插件端采集（需采集节点已登录 YouTube 且被管理端设为「采集境外/境外专属」）。**1 点数/页（约 20 条/页），按实采条数退差，零结果全额返还（注册送 10 点）。**
---

# YouTube 频道作品 Skill（yt-channel）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name yt-channel` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name yt-channel --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 YouTube 频道链接（每任务 1 个频道）+ 页数 + 标签页 → 派发给已登录 YouTube 且设为境外专属的采集节点（插件端 `sites/youtube.js` 打开频道页滚动采集）→ 导出 CSV（Excel 直开）。

- **能采什么**：频道 ID、频道名、频道链接、标签页、频道信息 JSON（`channel_json`：ID/名称/简介/订阅者文本/订阅数/vanity URL）、作品列表（视频 ID、标题、频道名、播放量文本/数值、发布时间、时长、封面、链接）。
- **计费方式**：1 点数/页（每页约 20 条），按实采条数退差；零结果全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 YouTube。
- **不支持**：视频详情（用 `yt-collect`）、关键词搜索（用 `yt-search`）、评论（用 `yt-comments`）；每任务仅 1 个频道。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name yt-channel --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **每页 1 点数 = 0.1 元**（每页约 20 条）；按实采条数退差。
- 注册即送 **10 免费点数**（可采 2 页）；充值或大量购买可享优惠，请联系客服 **18722121663**。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--url` | 频道链接或裸 `UC...` 频道 ID（每任务只收 **1 个**） | — |
| `--tab` | 频道标签页：`videos`（视频）/ `shorts` / `posts`（帖子） | `videos`（若链接自带 `/shorts` 等后缀则取链接后缀） |
| `--pages` | 采集页数，整数 1~10 | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 链接自带标签页后缀（如 `/@openai/videos`、`/channel/UC.../shorts`）时会自动识别；`--tab` 优先级更高。
- 实际下发目标条数 `target_count = pages × 20`。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：10 免费点数在注册成功后发放。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 YouTube。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name yt-channel --ai-entry <ai-entry>
node cli.js login --link --skill-name yt-channel --ai-entry <ai-entry>
node cli.js submit --url <频道链接> [--tab videos|shorts|posts] [--pages 2] [--wait] --skill-name yt-channel --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name yt-channel --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out yt_channel.csv] --skill-name yt-channel --ai-entry <ai-entry>
node cli.js quota --skill-name yt-channel --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
# 频道视频（默认 videos）
node cli.js submit --url "https://www.youtube.com/@openai" --pages 2 --wait --skill-name yt-channel --ai-entry <ai-entry>

# Shorts 标签页（链接后缀或 --tab 均可）
node cli.js submit --url "https://www.youtube.com/@openai/shorts" --pages 1 --wait --skill-name yt-channel --ai-entry <ai-entry>
node cli.js submit --url "UCXZCJLdBC09xxGZ6gcdrc6A" --tab posts --pages 1 --wait --skill-name yt-channel --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 频道作品.csv --skill-name yt-channel --ai-entry <ai-entry>
```

CSV 两段：`# 任务汇总`（`client_id,channel_id,channel_name,channel_url,tab,status,collected_count,requested_pages,settle_charged,refunded_diff,fail_reason`）+ `# YouTube频道作品明细`（`channel_id,channel_name,channel_url,tab,channel_json,video_id,title,video_channel,views_text,view_count,published_text,duration,thumbnail,url,raw_json,fetched_at`）。

## 支持的链接

```
https://www.youtube.com/@openai
https://www.youtube.com/@openai/videos | /shorts | /posts
https://www.youtube.com/channel/UCXZCJLdBC09xxGZ6gcdrc6A
https://www.youtube.com/c/<name>
https://www.youtube.com/user/<name>
UCXZCJLdBC09xxGZ6gcdrc6A                    （裸频道 ID）
```

视频页、播放列表、搜索结果、其它站点链接一律拒绝，**提交前就报错、不扣费**。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name yt-channel --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --url <频道链接> --pages 1 --wait`，检查 `channel_name` / 实采条数。
3. **确认后加页**：按需 `--pages 2~10` 或切换 `--tab shorts/posts` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 频道作品.csv`。
5. **汇报**：说清频道名、标签页、实采条数、实收点数（`settle_charged`）。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 链接不是频道 / 一次提交多个频道 / `--tab` 非法 / 页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 YouTube | 让用户登录后重提；全额返还 |
| 任务 `failed` + 未采到作品 | 频道不存在 / 无内容 / 接口异常 | 零结果已全额返还，可核对频道链接后重试 |
| 任务 `failed` + 业务不可用 | 频道内容不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 点数/页**（每页约 20 条），预扣 `pages × 1`。
- 实采不足目标条数（`pages × 20`）→ 按实采条数折算退差（`refunded_diff`）。
- 零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**。
- 频道业务侧不可用（`unavailable`）→ **不返还**。

## 红线

- **不要一次提交多个频道**：本能力每任务只收 1 个频道，多频道请分多次 `submit`。
- **不要把视频链接当频道链接**：要采某个视频用 `yt-collect`。
- **不要承诺「一定能采到」**：频道可能不存在、无内容或标签页为空。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准。
- **不要把 token 写进日志或聊天记录**。
