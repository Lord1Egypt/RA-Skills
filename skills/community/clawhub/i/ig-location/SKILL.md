---
name: ig-location
slug: ig-location
displayName: Instagram 地点页作品采集
version: 1.0.0
description: Instagram 地点页作品采集工具（INS / IG 地点 POI 下的公开帖子与 Reel 列表）。当用户给出 Instagram 地点页链接（instagram.com/explore/locations/<纯数字id>/...，可带地点 slug 或 /recent/ 结尾）或 3~30 位纯数字 location_id，需要按热门 top 或最新 recent 标签采集该地点下的公开作品（post_id、shortcode、正文 description、作者、点赞/评论/播放数、封面与媒体地址等）并导出 CSV（Excel 直开），或提到"Instagram地点作品/IG地点页采集/按地点采帖子/ins POI作品/location_id采集"时使用本 skill。走标准 /api/v1、token 计费（1 点/20 条，unit=page20，unit_label=页（20条），按实采退差，真实 0 结果全额退差并成功返回）。只支持 IG 地点页链接（纯数字 ID 段）或纯数字 location_id（不支持 c12345 城市聚合 ID）；需采集节点已登录 Instagram 且被管理端设为「采集境外/境外专属」（境外专属节点）。
---

# Instagram 地点页作品采集 Skill（ig-location）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name ig-location` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name ig-location --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 Instagram 地点页链接或纯数字 `location_id` + 标签 `tab` + 页数（能力 `ig_location`，`POST /api/v1/platform/tasks`）→ 派发给「采集境外（境外专属）」且已登录 Instagram 的采集节点 → 采集该地点下的公开作品 → 导出 CSV（Excel 直开）。

- **能采什么**：指定地点（POI）在 `top`（热门）或 `recent`（最新）标签下的公开作品列表。任务结果含地点标识、`tab`、`requested_pages`、`collected_count`、`notes` 作品列表（`post_id`、`shortcode`、`url`、`title`、`description`（正文 caption，**不是 `desc`**）、`create_time`、`media_type`、`digg_count`、`comment_count`、`share_count`、`play_count`、`author_sec_uid`、`author_nickname`、`cover_url`、`image_urls`、`play_urls` 等，以服务端导出为准）。
- **只收地点页 / 纯数字 location_id**：地点路径第一段 ID 必须是 **3~30 位纯数字**（正则口径 `^/explore/locations/(\d{3,30})(?:/|$)`）；**不支持 `c12345` 这类带字母的城市聚合 ID**，也不收 `/p/`、`/reel/` 作品链接或主页链接。
- **tab 标签与页数**：`tab` 取 `top`（默认，兼容 `popular`→`top`）或 `recent`；每页 20 条（`unit_label` 为「页（20条）」，`unit="page20"`，`PER_UNIT=20`），`target_count = pages × 20`。
- **计费方式**：**1 点/20 条（unit=page20，price=1）**，预扣 `pages` 点，按实采条数退差；真实 0 结果全额退差并成功返回。
- **★ 节点要求**：采集节点必须为境外专属（管理端设为「采集境外」）且已登录 Instagram；只支持 IG 地点链接或 location_id。
- **⚠️ CDN 链接时效**：`cover_url` / `image_urls` / `play_urls` 会过期，需下载请尽快；单条作品更完整详情可用其 `url` 再调 `ig-collect`。

## 点数不足怎么办（自动扫码充值）

- 余额不足时 CLI 可能自动建充值单并返回二维码（stdout JSON 的 `message` 或 `qr_markdown` / `qr_image` / `qr_file`）。**AI 必须把二维码直接渲染在对话里给用户看**，扫码到账后重跑原命令。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name ig-location --ai-entry <ai-entry>`（可加 `--channel alipay` 或 `--channel wechat`）。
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
| `--url` | Instagram 地点页链接或 3~30 位纯数字 `location_id` | — |
| `--location-id` | `--url` 的别名（地点链接或纯数字 location_id） | — |
| `--poi-id` | `--url` 的别名（地点链接或纯数字 location_id） | — |
| `--tab` | `top`（热门）或 `recent`（最新）；兼容 `popular`→`top`，大小写不敏感；其它值本地 UsageError 拒绝 | 见下方推断规则 |
| `--pages` | 采集页数，整数 1~10（目标条数 `pages × 20`） | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |

### 输入与 tab 判定规则

- **纯数字 location_id**：输入为 3~30 位纯数字时，item `payload` 为：
  `{"location_id": "<digits>", "tab": "<top|recent>", "pages": N}`（未传 `--tab` 时 `tab` 取 `top`）。
- **URL 输入**：必须是 `https://www.instagram.com/explore/locations/<3~30位纯数字id>/...`（允许 `http(s)://` 或省略协议写 `www.instagram.com/...`；可带 slug 如 `/walt-disney-concert-hall/`，或结尾 `/recent/`）。item `payload` 为：
  `{"url": "<原始url>", "tab": "<top|recent>", "pages": N}`。
  - 若**用户显式传了 `--tab`**：以 `--tab` 为准。
  - 若**未显式传 `--tab`** 且 URL 路径以 `/recent/`（或 `/recent`）结尾：`tab` 取 `recent`；否则取 `top`。
- `c12345` 这类非纯数字字符串会走 URL 解析与地点路径校验并失败（UsageError，退出码 1，不提交不扣费）。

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
node cli.js register --link --skill-name ig-location --ai-entry <ai-entry>
node cli.js login --link --skill-name ig-location --ai-entry <ai-entry>
node cli.js submit --url <地点页链接或location_id> [--tab top|recent] [--pages 2] [--wait] --skill-name ig-location --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name ig-location --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out ig_location.csv] --skill-name ig-location --ai-entry <ai-entry>
node cli.js quota --skill-name ig-location --ai-entry <ai-entry>
node cli.js logout --skill-name ig-location --ai-entry <ai-entry>
node cli.js config show
```

### version

```json
{"ok":true,"data":{"name":"ig-location","version":"1.0.0","capability":"ig_location"}}
```

### submit 示例与 payload

```bash
# 纯数字 location_id → payload: {"location_id":"212988109","tab":"top","pages":2}
node cli.js submit --url "212988109" --pages 2 --wait --skill-name ig-location --ai-entry <ai-entry>

# 带 slug 的地点链接 → payload: {"url":"https://www.instagram.com/explore/locations/212988109/walt-disney-concert-hall/","tab":"top","pages":1}
node cli.js submit --url "https://www.instagram.com/explore/locations/212988109/walt-disney-concert-hall/" --skill-name ig-location --ai-entry <ai-entry>

# URL 以 /recent/ 结尾且未显式传 --tab → tab 自动取 recent；--poi-id / --location-id 也是可用别名
node cli.js submit --poi-id "https://www.instagram.com/explore/locations/212988109/recent/" --pages 2 --skill-name ig-location --ai-entry <ai-entry>

# 显式 --tab recent
node cli.js submit --location-id "212988109" --tab recent --pages 3 --wait --skill-name ig-location --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 地点作品.csv --skill-name ig-location --ai-entry <ai-entry>
```

CSV 由服务端导出（以服务端导出为准），正文列名是 `description`。

## 典型工作流（agent 照此执行）

1. 确认输入是 `/explore/locations/<纯数字id>/` 地点页链接或 3~30 位纯数字 `location_id`（`c12345` 城市聚合 ID 不支持，请让用户提供具体数字 POI 链接）。
2. 需要最新作品传 `--tab recent`（或给 `/recent/` 链接），默认热门 `--tab top`。
3. `quota` 确认登录与余额后，先 `--pages 1 --wait` 试水，再按需加页。
4. `export <task_id> --wait --out 地点作品.csv` 导出 CSV。
5. 汇报实采条数、实收点数 `settle_charged`、退差点数 `refunded_diff`，并提醒 CDN 链接时效。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / 退出码 1 | 非 IG 地点路径、`c12345` 城市聚合 ID、location_id 非 3~30 位纯数字、`--tab` 非 top/recent/popular、页数越界 | 按提示修正链接、location_id 或 `--tab` 后重试，未提交不扣费 |
| 任务 `failed` + 无可用节点 / 未登录 | 没有「采集境外」在线节点或节点未登录 Instagram | 提示用户配置境外专属节点并登录 IG |
| `collected_count = 0` 且任务成功 | 该地点该标签下无公开作品或页面未加载出 | 真实零结果已全额退差，可换 `--tab top` 或换地点重试 |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 引导充值或联系客服 |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |

## 红线

- **不要提交 `c12345` 城市聚合 ID 或非地点路径**：本能力只支持 3~30 位纯数字 location_id 与 `/explore/locations/<纯数字id>/` 链接。
- **不要承诺「一定能采满 pages×20 条」**：结果受地点公开作品数量与 IG 风控影响，按实采退差、真零全额退差。
- **不要编造结果**：以导出的 CSV / `result.notes` 为准，正文列是 `description`。
- **不要把 token 写进日志或聊天记录**。
