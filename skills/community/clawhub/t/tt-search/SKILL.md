---
name: tt-search
slug: tt-search
displayName: TikTok 关键词搜索
version: 1.0.0
description: 在用户明确要求按关键词搜索 TikTok 视频/综合结果/用户/图文，或附带平台热搜词与猜你想搜时使用。支持 tab=video（默认）/top/user/photo，不支持直播 live（1 点/20 条主结果，按实采退差；用户 tab 按实采用户数计）。需境外专属采集节点（登录 TikTok；user/photo tab 与热搜词需插件 ≥1.43.0）。
---

# TikTok 关键词搜索 Skill（tt-search）

能力名 `tt_search`（网关事件 `tt_search_task`），走 `/api/v1/platform/tasks`。单价 **1 点数/20 条主结果**（`unit=page20`）。

## 合规与使用边界（AI 必须遵守）

1. **由用户明确搜索意图发起**：只在用户给出搜索关键词或明确授权的主题词时调用，不擅自大规模遍历或拼凑关键词抓取。
2. **不支持直播搜索**：TikTok 协议没有 `live` 标签页采集，传 `tab=live` 会被 CLI 与服务端直接拒绝（不扣费），不要反复尝试。
3. **尊重著作权与平台规则**：结果中的作品文案、图片、视频直链版权归作者所有，汇报时附作品链接与作者；CDN 直链有时效。
4. **大 ID 用字符串**：`aweme_id`、`uid`、`sec_uid` 按字符串读取，避免浮点精度丢失。

## 调用流程与 CLI 用法

```bash
node cli.js submit --keyword "camping gear" --pages 2 --wait --skill-name tt-search --ai-entry <ai-entry>
node cli.js submit --keyword "charlidamelio" --tab user --wait --skill-name tt-search --ai-entry <ai-entry>
node cli.js submit --keyword "cats" --tab video --include-trending --wait --skill-name tt-search --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_search.csv --skill-name tt-search --ai-entry <ai-entry>
```

参数说明：
- `--keyword <词>`（或位置参数关键词，或 `--search-url "https://www.tiktok.com/search?q=..."` 自动提取 `q`/`keyword`）：关键词最长 200 字、不含换行。
- `--tab`：`video`（默认，视频）/ `top`（综合）/ `user`（用户卡）/ `photo`（图文作品）。支持别名 `videos/general/users/photos`。**不支持 `live`**。
- `--pages`：1–10 整数页（默认 1），`target_count = pages × 20`。
- `--include-trending`：payload 带 `include_trending: true`，插件在结果末尾追加 `trending_words`（平台热搜词）与 `suggested_words`（猜你想搜）。
- **版本要求**：`tab=video` 与 `tab=top` 用基础 `tt_search` 即可；`tab=user`、`tab=photo` 与 `include_trending` 需插件 **≥1.43.0**（服务端下发时额外要求节点 `features` 含 `tt_challenge` 作为 ≥1.43.0 标记）。

## 协议与结果说明

- 服务端下发平铺 `data`：`keyword`（或 `search_url`）、`tab`、`search_type`、`target_count`、`include_trending`（仅 true 时下发）、`scroll_interval_ms`、`no_new_content_rounds`。
- 插件回传：
  - `video` / `top` / `photo`：`{keyword, videos: [29键aweme...], collected_count}`，落库 **`tt_search_videos`**（`keyword`、`tab` + 30 个作品列）。
  - `user`：`{keyword, tab:"user", users: [10键用户...], collected_count}`，用户 10 键为 `uid, sec_uid, unique_id, nickname, signature, avatar_url, follower_count, total_favorited, is_verified`（加 `profile_url` 落库），落库 **`tt_search_users`**。`user` 模式下 `result.notes` 即为 `users` 列表，`result.users` 也一并返回。
  - `include_trending=true` 时结果含 `trending_words` 与 `suggested_words` 数组。

## 计费说明

- `video`/`top`/`photo`：按实采作品条数结算，`ceil(collected / 20)` 点，最多预扣 `pages` 点，差额自动退回；零结果全额退差。
- `user`：按实采**用户数** `len(users)` 结算（每 20 个 1 点）。
- 接口异常 `api_error`、节点超时无响应：任务失败并**全额返还**预扣点数。`tab=user` 等扩展参数若因节点插件 <1.43.0 报参数不支持，请升级节点插件后重试。

## 前置条件

- Node.js ≥ 18；首次执行 `login --link` 或 `register --link` 扫码授权。
- 节点 `features` 含 `tt_search`，浏览器已登录 TikTok，管理端设为**「境外专属」**。

## 输出与错误处理

- **stdout 只输出 JSON**，提示走 stderr；退出码 `0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 遇到未登录、验证码或风控：停止重试，告知用户在采集节点浏览器自行处理。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-search --ai-entry claude-code`。
