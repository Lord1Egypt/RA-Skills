---
name: tt-challenge
slug: tt-challenge
displayName: TikTok 话题作品
version: 1.0.0
description: 在用户明确指定 TikTok 话题名或话题链接并要求查看话题详情与相关作品时使用。返回话题 ID、简介、播放量、作品数、封面与话题作品流（1 点/20 条作品，按实采退差；话题不可见不返还）。需境外专属采集节点（插件 ≥1.43.0，登录 TikTok）。
---

# TikTok 话题作品 Skill（tt-challenge）

能力名 `tt_challenge`（网关事件 `tt_challenge_task`），走 `/api/v1/platform/tasks`。**插件 v1.43.0 新增能力**，单价 **1 点数/20 条作品**（`unit=page20`）。

## 合规与使用边界（AI 必须遵守）

1. **由用户指定话题**：只在用户明确给出话题名或 `/tag/<name>` 链接并要求采集时调用，不自行批量枚举话题。
2. **不绕过权限或风控**：话题不存在、封禁或不可见按 `unavailable` 业务终态处理（**不返还**）。
3. **尊重著作权**：作品文案与媒体版权归作者所有，汇报时附原作品链接与作者署名；CDN 直链有时效。

## 调用流程与 CLI 用法

```bash
node cli.js submit --hashtag "#cats" --pages 2 --wait --skill-name tt-challenge --ai-entry <ai-entry>
node cli.js submit --challenge-url "https://www.tiktok.com/tag/cats" --pages 1 --wait --skill-name tt-challenge --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out tt_challenge.csv --skill-name tt-challenge --ai-entry <ai-entry>
```

输入规则：
- `hashtag`（话题名，可带 `#`，不含空白、`#`、`/`、`?`，长度 ≤100）或 `challenge_url`（`https://www.tiktok.com/tag/<name>` 链接）。服务端下发时同时给平铺 `hashtag` 与规范 `challenge_url`。
- **不支持仅给纯数字 `challenge_id` 定位话题**：CLI 会拒绝纯数字 `hashtag` 输入，请让用户提供话题文字名或话题页链接。
- `--pages`：1–10 整数（默认 1），`target_count = pages × 20`。

## 协议与结果说明

- 插件回传 **8 键**：`{hashtag, challenge_id, desc, view_count, video_count, cover_url, videos: [29键aweme...], collected_count}`（`view_count`/`video_count` 为字符串）。
- 落库 **`tt_challenge_videos`**：`hashtag`、`challenge_id`、`challenge_desc`（来自 `desc`）、`view_count`、`video_count` + 30 个作品列。返回 `result` 同时带 `challenge_id`、`desc`、`view_count`、`video_count`、`cover_url`。

## 计费说明

- 1 点/20 条作品（`unit=page20`），预扣 `pages` 点，按实采作品数结算退差，**零作品全额退差**。
- 外层 `status="ok"` + `result.fail_kind="unavailable"`（话题不存在/封禁/不可见）为业务终态**不返还**；外层 `status="failed"` + 顶层 `fail_kind="api_error"`（接口异常/首包 25s 超时等）或节点超时无响应**全额返还**。

## 前置条件

- Node.js ≥ 18；首次执行 `login --link` 或 `register --link` 扫码授权。
- 节点插件 **≥1.43.0**，`features` 同时含 `tt_challenge` 与 `tt_music`（v1.43.0 标记，整单下发无需额外 `extra_features` 即可匹配 `tt_challenge`），浏览器已登录 TikTok，管理端设为**「境外专属」**。

## 输出与错误处理

- **stdout 只输出 JSON**，提示走 stderr；退出码 `0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败。
- 若提示找不到支持 `tt_challenge` 的节点，说明节点插件版本 <1.43.0 或未勾选 TikTok 平台，请升级/重载插件后再试，不要高频重提。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-challenge` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tt-challenge --ai-entry claude-code`。
