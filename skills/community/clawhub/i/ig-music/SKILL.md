---
name: ig-music
slug: ig-music
displayName: Instagram 音乐页作品采集
version: 1.0.0
description: Instagram 音乐页 Reel 作品流采集工具（INS / IG 音乐链接、audio_id 采集用了这首音乐的 Reel 视频列表）。当用户给出 Instagram 音乐页链接（instagram.com/reels/audio/<id>/）或 5~30 位纯数字 audio_id，需要采集「使用了该音乐」的 Reel 作品流（已过滤混排，返回 shortcode、正文 description、作者、点赞/评论/播放数、封面与媒体地址等）并导出 CSV（Excel 直开），或提到"Instagram音乐作品/IG音乐页采集/同款BGM视频/ins音乐下的Reel/按audio_id采视频"时使用本 skill。走标准 /api/v1、token 计费（1 点/20 条，unit=page20，unit_label=页（20条），按实采退差，真实 0 结果全额退差并成功返回）。只支持 IG 音乐页链接或 audio_id（不收 /p/、/reel/ 单作品链接）；需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」（境外专属节点）。
---

# Instagram 音乐页作品采集 Skill（ig-music）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-music` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-music --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Instagram 音乐页链接或 `audio_id` + 页数（能力 `ig_music`，`POST /api/v1/platform/tasks`）→ 派发给「采集境外（境外专属）」且已登录 Instagram 的采集节点 → 采集**属于该音乐的 Reel 作品流（已过滤混排）** → 导出 CSV（Excel 直开）。

- **能采什么**：使用该音乐（BGM）的 Reel 作品列表流（服务端/插件侧已过滤非该音乐的混排内容）。结果字段包含音乐标识、`requested_pages`、`collected_count`、`notes` 作品列表（帖子字段含 `post_id`、`shortcode`、`url`、`title`、`description`（正文 caption，**不是 `desc`**）、`create_time`、`media_type`、`digg_count`、`comment_count`、`share_count`、`play_count`、`author_sec_uid`、`author_nickname`、`cover_url`、`image_urls`、`play_urls` 等，以服务端导出为准）。
- **只收音乐页 / audio_id**：本能力收 `https://www.instagram.com/reels/audio/<id>/` 音乐页或 5~30 位纯数字 `audio_id`；**不收 `/p/`、`/reel/` 单作品链接**（要单作品详情用 `ig-collect`，要某博主主页作品用 `ig-profile`，要关键词/话题搜索用 `ig-search`）。
- **目标条数与计费单位**：每页默认 20 条（`unit_label` 为「页（20条）」，`unit="page20"`，`PER_UNIT=20`），目标条数 `target_count = pages × 20`。
- **计费方式**：**1 点/20 条（unit=page20，price=1）**，预扣 `pages × price` 点，按实采条数退差；真实 0 结果（零条）为成功返回并全额退差；接口/节点异常按服务端规则返还。
- **★ 节点要求**：采集节点必须是境外专属（管理端设为「采集境外」）且浏览器已登录 Instagram；只支持 IG 音乐链接或 audio_id。
- **⚠️ CDN 链接时效**：`cover_url` / `image_urls` / `play_urls` 为 Instagram CDN 签名地址会过期，需要媒体文件请尽快下载；单条作品更完整字段可用其 `url` 再调 `ig-collect`。

## 点数不足怎么办（自动扫码充值）

- 余额不足时 CLI 可能自动建充值单并在 stdout JSON 返回二维码（`qr_markdown` / `qr_image` / `qr_file`）。**AI 必须把二维码直接渲染在对话里给用户看**，扫码到账后重跑原命令。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-music --ai-entry <ai-entry>`（可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 点/20 条（0.1 元 / 20 条）**，`unit_label`：页（20条）；按实采条数退差，真实零结果全返。
- 注册即送 **10 免费点数**；充值或大量购买可享优惠，请联系客服 **18722121663**。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--url` | Instagram 音乐页链接（`/reels/audio/<id>/`）或 5~30 位纯数字 `audio_id` | — |
| `--music-url` | `--url` 的别名（音乐页链接或 audio_id） | — |
| `--audio-id` | 音乐 ID 别名参数（5~30 位纯数字，也可传 `--audio-id <id>`） | — |
| （位置参数） | 也可直接 `node cli.js submit <音乐页链接或audio_id>` | — |
| `--pages` | 采集页数，整数 1~10（目标条数 `pages × 20`） | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |

- 每个任务只收 **1 个**音乐页链接或 audio_id；未提供或同时提供多个会在本地报 UsageError（退出码 1，未提交未扣费）。
- **输入解析规则**：
  - 5~30 位纯数字 → item `payload` 为 `{"audio_id": "<digits>", "pages": N}`。
  - 否则必须是 `/reels/audio/<id>/` 音乐链接（允许 `https://www.instagram.com/reels/audio/<id>/`、`http://...` 或 `www.instagram.com/reels/audio/<id>/` 写法）→ item `payload` 为 `{"url": "<原始链接>", "pages": N}`。
  - 非 `/reels/audio/` 路径（如 `/p/`、`/reel/` 作品链接）本地直接 UsageError 拒绝并提示本能力收音乐页而非单作品。

## 前置条件

- **Node.js ≥ 18**（零 npm 依赖）。
- **不注册不登录没有点数**：首次使用先 `register --link` 或 `login --link`，token 自动保存。
- 配置文件 `~/.xhs-platform/config.json`（可用 `XHS_CONFIG_PATH` 覆盖）；后端默认 `https://st.aidata366.com`，可用 `--base-url` 或 `config set base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端设为「采集境外/境外专属」，插件在线，浏览器已登录 Instagram。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```bash
node cli.js version
node cli.js register --link --skill-name ig-music --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-music --ai-entry <ai-entry>
node cli.js submit --url <音乐页链接或audio_id> [--pages 2] [--wait] --skill-name ig-music --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name ig-music --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out ig_music.csv] --skill-name ig-music --ai-entry <ai-entry>
node cli.js quota --skill-name ig-music --ai-entry <ai-entry>
node cli.js logout --skill-name ig-music --ai-entry <ai-entry>
node cli.js config show
```

### version

```json
{"ok":true,"data":{"name":"ig-music","version":"1.0.0","capability":"ig_music"}}
```

### submit 示例与 payload

```bash
# 音乐页链接（item payload: {"url":"https://www.instagram.com/reels/audio/123456789/","pages":2}）
node cli.js submit --url "https://www.instagram.com/reels/audio/123456789/" --pages 2 --wait --skill-name ig-music --ai-entry <ai-entry>

# audio_id（item payload: {"audio_id":"123456789","pages":3}）
node cli.js submit --audio-id "123456789" --pages 3 --wait --skill-name ig-music --ai-entry <ai-entry>

# 位置参数与 --music-url 别名
node cli.js submit "www.instagram.com/reels/audio/123456789/" --pages 1 --skill-name ig-music --ai-entry <ai-entry>
node cli.js submit --music-url "123456789" --pages 1 --skill-name ig-music --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 音乐作品.csv --skill-name ig-music --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准），正文列名是 `description`。

## 典型工作流（agent 照此执行）

1. 确认用户提供的是音乐页 `/reels/audio/` 链接或 `audio_id`（若是 `/reel/` 单作品链接，说明本能力采「该音乐下的作品流」而非单条详情，单条详情改用 `ig-collect`）。
2. `quota` 确认登录与余额。
3. 先 `--pages 1 --wait` 试水，确认后按需 `--pages 2~10`。
4. `export <task_id> --wait --out 音乐作品.csv` 导出 CSV。
5. 汇报实采条数、实收点数 `settle_charged`、退差点数 `refunded_diff`，并提醒 CDN 链接时效。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / 退出码 1 | 未传参数、传了 `/p/` `/reel/` 等非音乐路径、audio_id 非 5~30 位纯数字、页数越界、一次传多个目标 | 按提示换音乐页链接或 audio_id 后重试，不会扣费 |
| 任务 `failed` + 无可用节点 / 未登录 | 没有「采集境外」在线节点或节点未登录 Instagram | 提示用户配置境外专属节点并登录 IG；按规则返还 |
| `collected_count = 0` 且任务成功 | 该音乐下无可用公开 Reel 或页面未加载出 | 真实零结果已全额退差，可换音乐重试 |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 引导充值或联系客服 |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |

## 红线

- **不要拿 `/p/` 或 `/reel/` 单作品链接冒充音乐页**：本能力只收音乐页 `/reels/audio/` 或 `audio_id`。
- **不要承诺「一定能采满 pages×20 条」**：结果受该音乐公开作品数量与 IG 风控影响，按实采退差、真零全额退差。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准，正文列是 `description`。
- **不要把 token 写进日志或聊天记录**。
