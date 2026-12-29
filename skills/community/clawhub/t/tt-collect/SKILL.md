---
name: tt-collect
slug: tt-collect
displayName: TikTok 作品详情查看
version: 1.0.0
description: 在用户明确给出具体 TikTok 作品链接或作品 ID 并要求查看详情时使用。返回作品文案、发布时间、视频/图文类型、图片与候选视频直链、音乐、话题、互动数据与作者信息（29 键 aweme 存 raw_json），可选附带作品页相关推荐作品（1 点/条，业务不可见不返还，接口异常全额返还）。需境外专属采集节点（插件开启 TikTok 能力并登录 TikTok）。
---

# TikTok 作品详情查看 Skill（tt-collect）

能力名 `tt_collect`（网关事件 `tt_collect_task`），走 `/api/v1/platform/tasks`，单价 **1 点数/条作品**。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户给出具体 TikTok 作品链接（或明确给出 15–25 位作品 ID）并要求查看详情时调用，不为凑数自行拼凑链接批量抓取。
2. **不绕过权限**：只读取当前登录账号在 TikTok 页面正常可见的内容。已删除、私密或账号受限等按 `unavailable` 业务终态处理（**不返还、不重试**），不得尝试绕过权限、验证码或风控。
3. **尊重平台条款与著作权**：文案与媒体版权归作者所有，汇报时优先给要点摘要并附原作品链接与作者署名；CDN 图片/视频直链有时效，提醒用户及时查看。
4. **标识用字符串**：`aweme_id`、`author_uid`、`sec_uid` 等按字符串处理，不要转成浮点数导致精度丢失。

## 调用流程与 CLI 用法

```bash
node cli.js submit --url "https://www.tiktok.com/@charlidamelio/video/7351234567890123456" --wait --timeout 400 --skill-name tt-collect --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name tt-collect --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_collect.csv --skill-name tt-collect --ai-entry <ai-entry>
# 附带作品页相关推荐作品（需节点插件 ≥1.43.0，不额外扣费）：
node cli.js submit --url 7351234567890123456 --include-related --wait --skill-name tt-collect --ai-entry <ai-entry>
```

支持的输入：
- `https://www.tiktok.com/@<handle>/video/<15-25位ID>`（视频，`media_type=42`）
- `https://www.tiktok.com/@<handle>/photo/<15-25位ID>`（图文，`media_type=2`）
- 含 `modal_id` / `item_id` / `aweme_id` 查询参数的 `tiktok.com` 链接，或直接给 15–25 位纯数字作品 ID（本地归一为标准链接后下发 `video_url` + `aweme_id`）
- 单次最多 **20 条**，支持 `--url` 多次传入或 `--file <每行一个链接>`；去重后计费。

## 参数与结果字段（result 与落库表）

- `--include-related`（可选，需插件 ≥1.43.0）：payload 中带 `include_related: true`。插件在 `result.related_videos` 返回最多 20 条相关推荐作品（同样 29 键 `aweme` 结构），落库 `tt_collect_related` 并在导出 CSV 中作为独立明细段附上；相关推荐不额外扣费，主作品仍按 1 点/条计。
- 服务端下发给插件的 `data` 为**平铺参数**（无 `options`/`params` 包裹）：`video_url`、`aweme_id`、可选 `username` / `media_type` / `include_related`。
- 落库主表 **`tt_aweme_details`**（30 个结构化列）：`aweme_id`、`url`、`title`（映射 `desc` 文案）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串）、`duration_ms`、`media_type`（42 视频 / 2 图文）、`digg_count`、`comment_count`、`collect_count`、`share_count`、`play_count`、`recommend_count`、`repost_count`（计数原为空串则存 NULL）、`author_sec_uid`、`author_uid`、`author_nickname`、`author_unique_id`、`item_title`、`mix_name`、`music_title`、`music_id`、`author_follower_count`、`author_total_favorited`、`is_top`、`topics`（逗号分隔话题字符串）、`cover_url`、`image_urls`（JSON 数组字符串）、`play_urls`（JSON 数组字符串）、`is_private`、`raw_json`（完整 29 键原始 JSON）。
- 返回 `result` 还包含：`aweme`（原始 29 键对象）、`notes`（解析后的作品明细数组）、`related_videos`、`collected_count`、`settle_charged`、`refunded_diff`。

## 计费说明

- 1 条作品 = 1 点数（`unit=item`）。外层 `status="ok"` 但 `result.fail_kind="unavailable"`（作品不存在/删除/私密）或外层 `status="failed"` 且 `fail_kind` 为 `not_video/unavailable/too_long` 均为业务终态**不返还**；`api_error`、节点无响应、超时等**全额返还**。

## 前置条件

- Node.js ≥ 18（内置 fetch，零 npm 依赖）。首次使用执行 `login --link` 或 `register --link` 由用户扫码授权。
- 采集节点：拆分插件已更新并在 `chrome://extensions` 重载、刷新 TikTok 页面；节点平台开关为 `all` 或 `tt`，`features` 含 `tt_collect`（`--include-related` 还需 `features` 含 `tt_challenge`，插件据此标识 ≥1.43.0）；节点浏览器已由用户本人登录 TikTok，且管理端已将该节点设为**「境外专属 / 采集境外」**（`tt` 与 `yt/tw/fb/ig/rd/th` 一样双向隔离，只派给境外专属节点）。
- 配置文件默认 `~/.xhs-platform/config.json`（可用 `--base-url`/`--token` 单次覆盖）。不要把 token 写进日志或聊天。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":...,"message":"..."}`；提示走 stderr。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 无可用境外专属节点、节点超时或接口 `api_error` 属服务侧失败，**点数全额返还**，可稍后重试，不要高频重复提交。
- 遇到未登录、验证码或风控提示：停止重试，告知用户在采集节点的浏览器里自行登录 TikTok 或完成验证。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-collect --ai-entry claude-code`。
