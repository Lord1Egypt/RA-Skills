---
name: th-collect
slug: th-collect
displayName: Threads 帖子详情查看
version: 1.1.0
description: 在用户明确给出某篇具体 Threads 帖子链接并要求查看详情时使用。返回帖子正文、作者用户名、发布时间、图片/视频地址、话题与点赞/评论/转发/引用数（1 点/帖，业务不可见不返还，接口异常全额返还）。仅面向用户主动指定的帖子按需查看，走用户自有境外专属节点插件（v1.40.0+，需登录 Threads）。
---

# Threads 帖子详情查看 Skill（th-collect）

能力名 `th_collect`（网关事件 `th_collect_task`），走 `/api/v1/platform/tasks`，单价 1 点数/帖。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户给出具体 Threads 帖子链接（或明确指定短码）并要求查看内容时调用。优先每次处理用户明确给出的链接，不为凑数自行搜索或拼凑 URL 名单循环抓取。
2. **不绕过权限**：只读取当前登录账号在 Threads 页面正常可见的内容。已删除、私密不可见、账号受限等按 `unavailable` 业务终态处理（不返还、不重试），不得尝试绕过权限、验证码或风控。
3. **尊重平台条款与著作权**：正文与媒体版权归作者所有。向用户汇报时优先给要点摘要并附原帖链接与作者署名；图片/视频 CDN 直链有时效，提醒用户需要时及时查看。
4. **标识用字符串**：`aweme_id`/`post_id`/`author_uid` 为十进制大数字符串，读取时按字符串处理，不要转成浮点数导致精度丢失。

## 调用流程与 CLI 用法

```bash
node cli.js submit --url "https://www.threads.com/@zuck/post/DAbc123XyZ" --wait --timeout 320 --skill-name th-collect --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name th-collect --ai-entry <ai-entry>
node cli.js export <task_id> --wait --out th_collect.csv --skill-name th-collect --ai-entry <ai-entry>
# 如需同时采集上游回复链父帖：
node cli.js submit --url "https://www.threads.com/@zuck/post/DAbc123XyZ" --include-upward --wait --skill-name th-collect --ai-entry <ai-entry>
```

支持的输入：
- `https://www.threads.com/@<用户名>/post/<短码>` 或 `https://www.threads.com/post/<短码>`（可带 query/hash）
- 短码 `code`（5–20 位 `A-Za-z0-9_-`）或数字 `post_id`

用户主页、搜索页或其他站点链接会在本地拒绝（退出码 1，不扣费）。

## 结果字段（result 与落库表 th_post_details）

- 标识：`post_id`（十进制数字帖 ID 字符串）、`code`/`shortcode`（短码）、`url`（规范帖子地址）。
- 内容：`title`、`description`（正文 desc）、`create_time`（`YYYY-MM-DD HH:mm:ss` 字符串，未取到为空串）、`media_type`（42=视频 / 2=其他）、`th_media_type`（原生 19/1/2/8）、`product_type`。
- 媒体：`image_urls`（JSON 数组字符串）、`play_urls`（JSON 数组字符串）、`cover_url`、`music_title`、`duration_ms`。
- 互动：`digg_count`、`comment_count`、`collect_count`、`share_count`、`play_count`、`repost_count`、`quote_count`（未知/隐藏为 `null`，不冒充 0）。
- 作者与扩展：`author_sec_uid`（username）、`author_uid`、`author_nickname`、`author_follower_count`、`is_top`、`topics`（话题字符串的 JSON 数组）、`is_reply`、`reply_to_id`、`reshare_count`（转发数，v1.40.0 新增）、`link_url`（链接预览地址）、`tag_name`（话题标签名）、`is_ghost_post`（是否 Ghost 帖）、`raw_json`（完整 62 键原始 JSON）。
- `--include-upward`（可选，v1.40.0+）：同时返回 `upward_count` 与 `upward_posts`（上游父帖列表，落库 `th_collect_upward`），导出 CSV 会附带上游父帖明细段。上游父帖不额外扣费，仍按主帖 1 点/条计。

## 计费说明

- 1 帖 = 1 点数（`unit=item`）。`fail_kind="unavailable"`（帖子不存在/删除/不可见）为业务终态**不返还**；`api_error`、节点无响应、超时等**全额返还**。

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

所有会访问后端 API 的命令必须携带 `--skill-name th-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-collect --ai-entry claude-code`。
