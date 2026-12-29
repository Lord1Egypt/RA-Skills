---
name: tt-comments
slug: tt-comments
displayName: TikTok 评论采集
version: 1.0.0
description: 在用户明确要求采集某条 TikTok 作品评论（主评论或含子回复展开）时使用。分步会话制：先免费 probe 探测作品信息与评论总数，再按步翻页/展开回复（每步 1 点数，本步 0 条返还），支持断点续等、过期结果自动收敛与免费 CSV 导出。需境外专属采集节点（登录 TikTok）。
---

# TikTok 评论采集 Skill（tt-comments）

能力名 `tt_comments`（`session_kind: "tt_comments"`），走**评论会话接口** `/api/v1/tt/comments/sessions`，**不走** `/platform/tasks` 整单任务。
⚠️ 插件协议中**不存在** `tt_comments_task` / `tt_comment_task` 整单事件（评论只在会话 `type:"session_step"` 下执行），也**没有** TikTok 弹幕（`tt_danmaku`）或直播（`tt_live*`）采集能力。Web 操作页：`/tt-comment-sessions.html`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出具体 TikTok 作品链接并要求采集评论时调用。
2. **建会话前先确认子评论范围**：默认 `mode=main` 只翻主评论（不主动展开回复）。若用户需要二级回复，加 `--with-subs`（即 `mode=both`）或 `--mode sub`；开启回复展开前**先询问用户**，因为 `expand`/`sub` 每步各扣 1 点。
3. **子评论计费与内嵌预览说明**：评论步进按步扣费（每步 1 点，本步 0 条返还）。注意插件会把首屏内嵌预览的 `sub_comments` 标记为已上报，**即使 `mode=main` 服务端也会把这些随主评论内嵌返回的回复一并落库保存**（不单独对它们计步），向用户汇报累计条数时以 `mains_collected`（主评论）与 `subs_collected`（子回复）为准。
4. **TikTok 不支持评论排序/过滤参数**：会话**不支持** `--sort` 或 `--filter-type`（服务端建会话只收 `url` 与 `mode`），不要传递或编造 `recent/top` 排序。
5. **遇到 3006 会话结束不要慌**：服务端在空闲租约到期或步进卡死兜底时会话过期，但已采数据保留。CLI 会自动收敛已采结果（前 5 条预览 + 自动导出 CSV）塞进错误 JSON 的 `data` 并退出码 5，请把已采结果如实交付用户，不要盲目重建会话重采。

## 调用流程与 CLI 用法

```bash
# 1) 建会话（免费，立即返回 status=probing，节点后台探测）
node cli.js start --url "https://www.tiktok.com/@user/video/7351234567890123456" --skill-name tt-comments --ai-entry <ai-entry>

# 2) 等探测就绪（probing → active，本地等待超时可重复执行，不影响服务端）
node cli.js wait --session <session_id> --max-wait 240 --skill-name tt-comments --ai-entry <ai-entry>

# 3) 确认后步进采集（每步 1 点；0 条或失败步返还本步点数）
node cli.js step --session <session_id> --page --skill-name tt-comments --ai-entry <ai-entry>
# 若 mode=both 且用户同意展开子回复（root 取自 page 返回的 expandable 列表）：
node cli.js step --session <session_id> --expand --root <cid> --skill-name tt-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name tt-comments --ai-entry <ai-entry>

# 4) 查看、导出与结束（均免费；finish 释放采集节点）
node cli.js status --session <session_id> --skill-name tt-comments --ai-entry <ai-entry>
node cli.js comments --session <session_id> --page 1 --page-size 100 --skill-name tt-comments --ai-entry <ai-entry>
node cli.js export --session <session_id> --out tt_comments.csv --skill-name tt-comments --ai-entry <ai-entry>
node cli.js finish --session <session_id> --skill-name tt-comments --ai-entry <ai-entry>

# 会话过期/中断后的兜底查看：
node cli.js watch --session <session_id> --skill-name tt-comments --ai-entry <ai-entry>
node cli.js inbox --days 7 --skill-name tt-comments --ai-entry <ai-entry>
```

## 参数与协议要点

- 建会话入参：`url`（必须是 `tiktok.com` 域名完整作品链接，含 `/video/<15-25位ID>`、`/photo/<id>` 或 `modal_id`；裸 `aweme_id` 不足以导航，服务端会规范化成 `https://www.tiktok.com/@handle/video/<id>` 或 `/photo/<id>` 形式下发 `video_url` 与 `post_url`）、`mode`（`main` / `both` / `sub`，默认 `main`）。
- 会话动作：`probe`（免费，返回作品信息与评论总数）、`page`（`{aweme_id, comments, has_more_main, expandable}`）、`expand`（`root_cid` + `expand_known` → `{root_cid, comments, sub_has_more}`）、`sub`（`expand_todo` 待展开列表推进）。`finish` 时服务端向插件发送 `session_end`（`dispatch_id:""`），该步不走 HTTP 回调。
- 评论为 **12 键**结构：`cid`、`text`、`image_urls`（图片 URL 数组）、`digg_count`（整数）、`ip_label`、`reply_comment_total`（整数）、`create_time`（秒级 Unix 时间戳整数）、`user`（`{uid, sec_uid, nickname, unique_id}`）、`stick_position`、`author_digged`、`reply_to_cid`（一级评论为空串）、`sub_comments`（内嵌预览回复数组）。
- 落库表：`tt_comment_sessions`（会话主表，`ref` 前缀 `ttcs`）、`tt_comments`（按 `user_id + aweme_id + cid` 去重）、`tt_comment_session_items`（会话-评论关联，记录主/子归属）。
- 会话失败 `fail_kind` 只有 `"unavailable"`（作品不可见等业务终态）或 `""`。网络/接口超时类错误服务端步内最多自动重试 2 次（**重试不重复扣费**，每次派发使用新 `dispatch_id`）；`unavailable`、未登录、风控或参数类错误不重试。

## 计费说明

- 单价 **1 点数/步**（`unit=step`），`probe` 免费；`page`/`expand`/`sub` 每步 1 点，**本步采集 0 条或步失败自动返还本步点数**（返回 `refunded_this_step`）。
- 翻页到尽头（`no_more` / `has_more_main=false`）不扣费；空闲租约默认 180 秒无操作自动过期（配置 `tt_comments.session_idle_lease_seconds`）。

## 前置条件

- Node.js ≥ 18；首次使用执行 `login --link` 或 `register --link` 由用户扫码授权。
- 节点 `features` 含 `tt_comments`（或插件上报别名 `tt_comment`），浏览器已登录 TikTok，且管理端设为**「境外专属 / 采集境外」**。

## 输出与错误处理

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`；会话结束（3006）收敛结果时退出码为 `5` 且 `data` 内含 `collected`、`comments_preview`、`csv_path` 等。
- 退出码：`0` 成功、`1` 参数错误、`2` 认证失败、`3` 点数不足、`4` 网络/服务不可达、`5` 业务失败或会话结束。
- 遇到未登录、验证码或风控：停止重试，告知用户在采集节点浏览器里自行登录 TikTok 或完成验证。

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tt-comments` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js sessions --skill-name tt-comments --ai-entry claude-code`。
