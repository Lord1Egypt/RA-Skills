---
name: th-profile
slug: th-profile
displayName: Threads 用户主页作品查看
version: 1.1.0
description: 在用户明确给出 Threads 用户主页（或用户名/用于定位作者的帖子链接）并要求查看其公开作品时使用。支持 threads/replies/media/reposts 四个子标签与博主 20 键资料，每 20 条 1 点数按实采退差。仅面向用户主动指定的主页按需查看，走境外专属节点插件（v1.40.0+，需登录 Threads）。
---

# Threads 用户主页作品查看 Skill（th-profile）

能力名 `th_profile`（网关事件 `th_profile_task`），计费单位 `page20`（1 点/20 条，按实采退差）。

## 合规与使用边界（AI 必须遵守）

1. 仅在用户明确指定某个 Threads 用户主页、用户名或用于解析作者的帖子链接时调用，针对用户想看的标签页与页数采集，不批量枚举陌生用户主页。
2. 只读取当前账号正常可见的内容：账号不存在、私密未关注等按 `unavailable` 业务终态处理（不返还），不尝试绕过隐私权限。
3. **`reposts` 归属说明**：`tab=reposts` 时返回的 `videos` 帖子归属**原作者**（每条 `author_*` 是原作者），而会话/结果里的 `sec_uid` 与 `blogger`（主页资料）是被访问的**转发者主页**。向用户展示时要说明这一点，不要把转发帖误报为该用户原创。

## 调用流程与 CLI 用法

```bash
node cli.js submit --profile-url "https://www.threads.com/@zuck" --tab threads --pages 1 --wait --timeout 360 --skill-name th-profile --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name th-profile --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out th_profile.csv --skill-name th-profile --ai-entry <ai-entry>
```

支持的 `--profile-url` 输入与 `tab`：
- 主页 URL：`https://www.threads.com/@<username>` 或子路径 `/@<username>/replies`、`/media`、`/reposts`（URL 自带子标签会作为默认 `tab`，显式 `--tab` 优先）。
- 帖子链接：`https://www.threads.com/@u/post/<短码>`（或传 `--post-url`）：插件先从帖子解析作者再打开主页（结果带 `resolved_from="post"`）。
- 裸用户名 `username` 或 `@username`。
- `tab` 白名单：`threads`（默认，别名 `post`/`posts`）/ `replies` / `media` / `reposts`；其它非法值直接报错不扣费。
- `--pages`：1–10，默认 1，`target_count = pages * 20`。插件作者解析在 in-flight 前完成，服务端超时 320s，CLI `--timeout` 建议 ≥360。

## 结果字段与落库

- `result` 含 `sec_uid`（即 username）、`tab`、`blogger_nickname`、`blogger`（20 键资料：`unique_id` 为 username，无单独 nickname 键，纯数字计数为字符串、缺失为 `""`）、`videos`（或 `notes`）、`collected_count`、`settle_charged`、`refunded_diff`、可选 `resolved_from`。
- 明细落库 `th_profile_posts`（含 `sec_uid`、`blogger_nickname`、`tab`、`blogger_json` 与各帖子字段）。

## 附加推荐用户（v1.40.0+）

`submit` 加 `--include-suggested-users`（payload `include_suggested_users: true`）时，结果额外返回 `suggested_users` 相似推荐用户卡列表，落库 `th_profile_suggested_users` 并在导出 CSV 中单独成段；仍按帖子页数 `page20` 计费，推荐用户不另计点。`blogger` 为完整 20 键博主资料（含 `profile_tags`、`recent_views`、`is_private` 等），完整存于 `blogger_json`。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。首次使用执行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：拆分插件已更新到 **v1.40.0+** 并在 `chrome://extensions` 重载、刷新 Threads 页面；节点平台开关为 `all` 或 `th`（`features` 含对应 `th_*` 能力）；节点浏览器已由用户本人登录 Threads，且管理端已将该节点设为**「境外专属 / 采集境外」**（Threads 与 `yt/tw/fb/ig/rd` 一样只派给境外专属节点，境外任务不派给普通节点）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用 `--base-url`/`--token` 单次覆盖）。不要把 token 写进日志或聊天。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 无可用境外专属节点、节点超时或接口 `api_error`（HTTP 5xx/首响超时等）属服务侧失败，**点数全额返还**，可稍后重试，不要高频重复提交。
- 遇到未登录、验证码或风控提示：停止重试，告知用户在采集节点的浏览器里自行登录 Threads 或完成验证。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name th-profile` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-profile --ai-entry claude-code`。
