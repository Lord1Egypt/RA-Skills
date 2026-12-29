---
name: rd-search
slug: rd-search
displayName: Reddit 关键词搜索采集
version: 1.1.1
description: Reddit 关键词搜索帖子流采集工具。当用户需要按关键词在 Reddit 搜索帖子（Posts，支持排序 relevance/hot/top/new/comments/comment_count），获取帖子标题、正文摘要、作者、社区、score、评论数、赞同率、封面与媒体链接并导出 CSV，或提到“Reddit搜索/reddit搜关键词/Reddit关键词采集”时使用本 skill。走浏览器插件端采集（插件 v1.38.0+，需采集节点已登录 Reddit 且设为「采集境外/境外专属」）。每 50 条目标 = 1 点数，按实采退差，真零结果全额退差。
---

# Reddit 关键词搜索采集 Skill（rd-search）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name rd-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name rd-search --ai-entry claude-code`。

封装平台后端（`/api/v1`）的 CLI：按关键词搜索 Reddit（默认帖子流 `posts`，插件 1.38.0 起支持 `search_type` = `posts`/`comments`/`communities`/`people`/`media` 五种类型），能力名 `rd_search`，网关事件 `rd_search_task`。后端按插件 `rdBuildSearchUrl` 规则统一构造 `search_url` 并平铺下发 `search_type`、`sort`、`t`、`subreddit`、`restrict_sr` 等参数：
- `posts` / `media`：结果桶取 `videos`（53 键帖子对象）；`t` 时间过滤与 `sort` 白名单 `relevance/hot/top/new/comments/comment_count`（`comment_count` 归一为 URL `sort=comments`）。
- `comments`：结果桶取 `comments`（27 键上下文评论：23 键评论 + `post_id/post_title/subreddit/parent_comment_id`）；排序仅 `relevance/top/new` 生效，URL 不拼 `t`。落库 `rd_search_items` 的 `post_id` 列存评论 `cid`，完整 27 键对象存 `raw_json`。
- `communities` / `people`：分别取 `communities`（13 键社区卡，`post_id` 列存 `subreddit_id/name`）或 `users`（9 键用户卡，`post_id` 列存 `username`），完整对象均在 `raw_json`。
- `subreddit`（如 `OpenAI` 或 `r/OpenAI`）开启版内搜索；显式传了非法社区名会在后端直接参数报错不扣费。`restrict_sr` 默认 true（传 `false` 或 `0` 关闭版内限定）。

- **计费**：`pages`（1~10，默认 1）× 50 条 = `target_count`（1 份 = 1 点数，unit=`page50`）。`pages` 是计费目标份数而非固定翻页数；插件按页面 partial 自驱动续页，预算内采集并去重。完成后按 `ceil(实采条数/50)` 结算、自动退差（`settle_charged`/`refunded_diff`）。健康零结果 `videos:[]` 全额退差。
- **结果字段**：`result.notes[]` 落表 `rd_search_items`（含 `keyword`、`search_type` 列），帖子类字段同 `rd-collect` 的 53 键清洗列（`post_id/url/title/description/.../link_url/flair/poll/...`），非帖子类映射通用可读列并将完整对象存 `raw_json`。**注意**：搜索卡片是精简投影，部分视频帖 `play_urls` 为空或 `duration_ms=0`；需要完整视频直链时，用 `rd-collect` 对 `videos[i].url` 补发详情任务。
- **真零 vs 接口异常**：只有插件确认空结果标识或健康 2xx 无续页时才返回 `collected_count:0` 正常退差；HTTP 429/5xx/持续无响应回 `fail_kind="api_error"`，服务端全额返还（不把失败伪装成 0 条）。帖子不可见类 `unavailable` 不返还。
- **依赖境外专属节点**：节点扩展 ≥1.38.0（已重载）、`features` 含 `rd_search`、浏览器登录 Reddit、节点设为「境外专属」。

## CLI 用法

```bash
node cli.js submit --keyword "openai" --pages 1 --wait --skill-name rd-search --ai-entry claude-code
node cli.js submit --keyword "claude code" --sort new --pages 2 --wait --skill-name rd-search --ai-entry claude-code
node cli.js submit --keyword "openai" --search-type comments --sort top --subreddit OpenAI --pages 1 --skill-name rd-search --ai-entry claude-code
node cli.js submit --search-url "https://www.reddit.com/search/?q=agents&type=posts&sort=top" --pages 1 --skill-name rd-search --ai-entry claude-code
node cli.js export <task_id> --wait --out rd_search.csv --skill-name rd-search --ai-entry claude-code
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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name rd-search --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

- `rd_search`：**1 点 / 50 条目标**（unit=`page50`，`price=1`），预扣 `pages` 点（1~10，默认 1），`target_count=pages*50`；按实采结算（不足部分 `refunded_diff` 自动退差），健康零结果全额退差。接口异常全额返还。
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

## 参数规约

| 参数 | 说明 |
|---|---|
| `--keyword` | 搜索关键词（≤200 字，可含空格；也可直接粘贴 Reddit `/search/?q=` 链接） |
| `--search-url` | 可选，直接指定 Reddit `/search/?q=...&sort=...` 链接（与 `--keyword` 二选一） |
| `--search-type` | 可选：`posts`（默认）/ `comments` / `communities` / `people` / `media` |
| `--sort` | 可选：`relevance`（默认）、`hot`、`top`、`new`、`comments`、`comment_count`（`comments` 类型仅 `relevance/top/new` 生效） |
| `--t` | 可选：`hour/day/week/month/year/all`（仅 `posts`/`media` 拼入 URL） |
| `--subreddit` | 可选版内搜索社区名或 `r/<社区>`；留空全局搜索 |
| `--restrict-sr` | 可选 `0` 或 `1`（默认 `1` 限定版内） |
| `--pages` | 目标份数 1~10（每份 50 条目标），默认 1 |
| `--wait` / `--timeout` | 等待完成（建议 `--timeout 320` 以上） |

非 Reddit 域名的 `--search-url` 或超长关键词在本地拒绝，不扣费。

## 命令清单

```bash
node cli.js submit --keyword "python" --pages 1 --wait --timeout 320 --skill-name rd-search --ai-entry <ai-entry>
node cli.js submit --keyword "llm" --sort top --pages 1 --wait --timeout 320 --skill-name rd-search --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name rd-search --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out rd_search.csv --skill-name rd-search --ai-entry <ai-entry>
```

## 结果字段与提示

- 明细在 `notes[]`（表 `rd_search_items`，多 `keyword` 列），字段同 `rd-collect`（`post_id/title/description/digg_count/comment_count/subreddit/play_urls/...`），结果另含 `target_count`、`collected_count`、`settle_charged`、`refunded_diff`。
- 搜索流是精简卡片：部分视频帖 `play_urls` 可能为空，若用户需要完整视频直链，可用 `rd-collect` 对搜到的帖子 `url` 补采详情（额外计费需说明）。
- 不要用本 skill 采指定用户/社区主页（用 `rd-profile`）或评论（用 `rd-comments`）。
