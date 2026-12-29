---
name: yt-search
slug: yt-search
displayName: YouTube 关键词搜索采集
version: 1.0.0
description: YouTube 关键词搜索采集工具。当用户给出关键词，需要按关键词搜索 YouTube 视频并采集视频 ID、标题、频道/频道 ID/是否认证、播放量、发布时间、时长、封面、链接，导出 CSV（Excel 直开），或提到"YouTube搜索/油管搜视频/按关键词找YouTube视频/YouTube关键词采集"时使用本 skill。走浏览器插件端采集（需采集节点已登录 YouTube 且被管理端设为「采集境外/境外专属」）。**1 点数/页（约 20 条/页），按实采条数退差，零结果全额返还（注册送 10 点）。**
---

# YouTube 关键词搜索 Skill（yt-search）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name yt-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name yt-search --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交关键词 + 页数 → 派发给已登录 YouTube 且设为境外专属的采集节点（插件端 `sites/youtube.js` 打开搜索结果页滚动采集）→ 导出 CSV（Excel 直开）。

- **能采什么**：关键词、视频 ID、标题、频道名/频道 ID/是否认证、播放量文本与数值、发布时间文本、时长、封面、视频链接。
- **计费方式**：1 点数/页（每页约 20 条），按实采条数退差；零结果全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 YouTube。
- **不支持**：粘贴链接当关键词（会报错）；视频详情用 `yt-collect`、频道作品用 `yt-channel`、评论用 `yt-comments`。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name yt-search --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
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
| `--keyword` | 搜索关键词（必填，最多 100 字；不要粘贴链接） | — |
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
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 YouTube。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name yt-search --ai-entry <ai-entry>
node cli.js login --link --skill-name yt-search --ai-entry <ai-entry>
node cli.js submit --keyword "AI news" [--pages 2] [--wait] --skill-name yt-search --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name yt-search --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out yt_search.csv] --skill-name yt-search --ai-entry <ai-entry>
node cli.js quota --skill-name yt-search --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --keyword "AI news" --pages 2 --wait --skill-name yt-search --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 搜索结果.csv --skill-name yt-search --ai-entry <ai-entry>
```

CSV 两段：`# 任务汇总`（`client_id,keyword,status,collected_count,requested_pages,settle_charged,refunded_diff,fail_reason`）+ `# YouTube关键词搜索结果明细`（`keyword,video_id,title,channel,channel_id,channel_verified,views_text,view_count,published_text,duration,thumbnail,url,raw_json,fetched_at`）。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name yt-search --ai-entry <ai-entry>`。
2. **先 1 页试水**：`submit --keyword "<关键词>" --pages 1 --wait`，检查结果条数与相关性。
3. **确认后加页**：按需 `--pages 2~10` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 搜索结果.csv`。
5. **汇报**：说清实采条数、实收点数（`settle_charged`）、是否零结果返还。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 关键词为空/超长/粘了链接、页数越界 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 YouTube | 让用户登录后重提；全额返还 |
| `collected_count = 0` | 关键词无结果 / 页面未加载出结果 | 已全额返还，可换关键词重试 |
| 任务 `failed` + 业务不可用 | 搜索结果不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与所需点数，引导充值或联系客服 |

## 计费规则提示

- **1 点数/页**（每页约 20 条），预扣 `pages × 1`。
- 实采不足目标条数（`pages × 20`）→ 按实采条数折算退差（`refunded_diff`）。
- 零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**。
- 关键词业务侧不可用（`unavailable`）→ **不返还**。

## 红线

- **不要把链接当关键词**：提交前就会报错；要采视频用 `yt-collect`，频道用 `yt-channel`。
- **不要承诺「一定能搜到」**：结果受关键词与 YouTube 搜索页影响，零结果只退点不保证有数。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准。
- **不要把 token 写进日志或聊天记录**。
