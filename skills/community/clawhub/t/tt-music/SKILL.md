---
name: tt-music
slug: tt-music
displayName: TikTok 音乐作品
version: 1.0.0
description: 在用户明确指定 TikTok 音乐 ID 或音乐链接并要求查看音乐详情或使用该音乐的作品时使用。返回音乐标题、作者、时长秒数、音频直链 play_url、封面与相关作品流（1 点/20 条作品，按实采退差；音乐下架不返还）。需境外专属采集节点（插件 ≥1.43.0，登录 TikTok）。
---

# TikTok 音乐作品 Skill（tt-music）

能力名 `tt_music`（网关事件 `tt_music_task`），走 `/api/v1/platform/tasks`。**插件 v1.43.0 新增能力**，单价 **1 点数/20 条作品**（`unit=page20`）。

## 合规与使用边界（AI 必须遵守）

1. **由用户指定音乐**：只在用户明确给出音乐链接或音乐 ID 并要求采集时调用，不自行批量抓取曲库。
2. **不绕过权限或风控**：音乐不存在或已下架按 `unavailable` 业务终态处理（**不返还**）。
3. **尊重音乐版权**：`play_url` 与作品媒体版权归权利人所有，仅供用户授权范围内使用；`play_url` 带时效签名，请提醒用户尽快下载。

## 调用流程与 CLI 用法

```bash
node cli.js submit --music-id "7351234567890123456" --pages 2 --wait --skill-name tt-music --ai-entry <ai-entry>
node cli.js submit --music-url "https://www.tiktok.com/music/original-sound-7351234567890123456" --wait --skill-name tt-music --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_music.csv --skill-name tt-music --ai-entry <ai-entry>
```

输入规则：
- `music_id`：15–25 位纯数字音乐 ID（直接给数字或用 `--music-id` 传均可）。
- `music_url`：`https://www.tiktok.com/music/<slug>-<15-25位ID>` 链接（也兼容 `/music/<id>`）；若同时传 `music_id` 与 `music_url` 且 ID 不一致，服务端会拒单。仅有 `music_id` 时服务端自动生成规范 `music_url = https://www.tiktok.com/music/music-<id>`。
- `--pages`：1–10 整数（默认 1），`target_count = pages × 20`。

## 协议与结果说明

- 服务端下发平铺 `data`：`music_id`、`music_url`、`target_count`、`scroll_interval_ms`、`no_new_content_rounds`。
- 插件回传 **8 键**：`{music_id, title, author_name, duration, play_url, cover_url, videos: [29键aweme...], collected_count}`（`duration` 为秒级整数）。
- 落库 **`tt_music_videos`**：`music_author`（来自 `author_name`）、`music_duration`（秒）、`music_play_url`、`music_cover_url` + 30 个作品列（作品行的 `music_title` 为音乐标题）。
- 返回 `result` 含 `music_id`、`music_title`（来自插件 `title` 的音乐标题，注意与作品的 `title` 区分）、`author_name`、`duration`、`play_url`、`cover_url`、`collected_count`。

## 计费说明

- 1 点/20 条作品（`unit=page20`），预扣 `pages` 点，按实采作品数结算退差，**零作品全额退差**。
- 外层 `status="ok"` + `result.fail_kind="unavailable"`（音乐不存在/下架/不可见）为业务终态**不返还**；外层 `status="failed"` + 顶层 `fail_kind="api_error"` 或节点超时无响应**全额返还**。

## 前置条件

- Node.js ≥ 18；首次执行 `login --link` 或 `register --link` 扫码授权。
- 节点插件 **≥1.43.0**（`features` 含 `tt_music`），浏览器已登录 TikTok，管理端设为**「境外专属」**。

## 输出与错误处理

- **stdout 只输出 JSON**，提示走 stderr；退出码 `0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 若提示找不到支持 `tt_music` 的节点，说明节点插件版本 <1.43.0 或未勾选 TikTok 平台，请升级/重载插件后再试。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-music` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-music --ai-entry claude-code`。
