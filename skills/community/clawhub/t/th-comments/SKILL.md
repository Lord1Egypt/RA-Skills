---
name: th-comments
slug: th-comments
displayName: Threads 帖子评论分步采集
version: 1.1.0
description: 在用户明确给出 Threads 帖子链接并要求查看其评论时使用。会话制分步采集：probe 免费探测帖子信息与评论数，随后每页主评论或每次回复展开 1 点数、0 条返还本步点数。仅面向用户主动指定帖子的按需查看，走境外专属节点插件（v1.40.0+，需登录 Threads；无整单任务、无弹幕）。
---

# Threads 帖子评论分步采集 Skill（th-comments）

能力名 `th_comments`（**只有分步会话 `session_kind="th_comments"`**，插件没有 `th_comments_task` 整单事件，也没有弹幕能力）。所有端点位于 `/api/v1/th/comments/sessions`。

## 合规与使用边界（AI 必须遵守）

1. 仅在用户明确指定某篇 Threads 帖子并要求看评论时建立会话；**开始计费步进前先向用户说明每步 1 点并确认采集范围**（只采主评论，还是同时采回复）。
2. 本工具服务端对瞬时接口错误/超时（`fail_kind=""`）会自动换新 `dispatch_id` 重试本步（最多 2 次、不重复扣费）；但 CLI 仍应由用户节奏驱动，不要写死循环无限刷 `step`。
3. 遇到帖子删除/私密不可见（`unavailable`）为业务终态（不返还，会话转失败/结束）；登录失效、风控或验证码时应停止并提示用户在浏览器中处理。

## 标准交互流程

```bash
# 1. 建会话（免费探测；--with-subs 开启回复展开 mode=both，默认 mode=main）
node cli.js start --url "https://www.threads.com/@user/post/Dabc123XyZ" --with-subs --skill-name th-comments --ai-entry <ai-entry>

# 2. 等探测就绪（status: probing → active），拿到评论总数/标题/作者
node cli.js wait --session <32位session_id> --max-wait 240 --skill-name th-comments --ai-entry <ai-entry>

# 3. 按步采集（每步 1 点；每次继续前告知用户扣费并征得同意）
node cli.js step --session <id> --page --skill-name th-comments --ai-entry <ai-entry>
node cli.js step --session <id> --expand --root <主评论cid> --skill-name th-comments --ai-entry <ai-entry>
node cli.js step --session <id> --sub --skill-name th-comments --ai-entry <ai-entry>

# 4. 查看/导出与结束
node cli.js comments --session <id> --page 1 --page-size 100 --skill-name th-comments --ai-entry <ai-entry>
node cli.js export --session <id> --out th_comments.csv --skill-name th-comments --ai-entry <ai-entry>
node cli.js finish --session <id> --skill-name th-comments --ai-entry <ai-entry>
```

其他命令：`status --session <id>`、`sessions [--status active]`、`watch --session <id>`、`inbox`、`quota`、`pay`、`login --link`。

## 关键契约与计费细节

- **URL**：只收 Threads 帖子链接（`https://www.threads.com/@user/post/<短码>` 或 `/post/<短码>`，或短码本身）；CLI 会归一化为 `https://www.threads.com/post/<短码>`。
- **排序与过滤（v1.40.0+）**：`start` 支持 `--sort recent|top`（`recent` 别名 `latest/new`，`top` 别名 `default/best`）与 `--filter-type <值>`（`[A-Za-z0-9_]{1,40}`，留空默认 `all`）。两者只在 `page/expand/sub` 步下发，`probe` 探测不携带；首次切换排序时插件跳转页面并回「正在切换评论排序, 自动重试本步」，服务端换新 `dispatch_id` 自动重试（最多 2 次），本步只扣一次点，已入库评论按 `cid` 幂等去重。除 `all` 外 `filter_type` 的具体取值尚未全部实测，默认建议留空。
- **mode 门禁**：`main`（默认，只翻主评论，`expand`/`sub` 会被拒绝）；`both`（`--with-subs`，允许 `page`/`expand`/`sub`）；`sub`（只允许 `sub`）。
- **重要：内嵌回复已入库**：插件 `page`/`sub` 返回主楼时会把随楼加载的内嵌预览 `sub_comments` 标记为「已交付」，之后 `expand`/`sub` 不会重发。服务端已把这些内嵌回复一并入库并计入会话统计，**即使 `mode=main` 也不丢弃**，避免永久漏数据。
- **步进返回**：`expand` 必带 `--root <root_cid>`；`sub` 返回 `comments`（本步回复）、`new_mains`（顺带加载的新主评论，服务端同样入库）、`sub_has_more`、`expandable`、`exhausted_roots`、`all_done`。`expand_state` 通过 `resume_pages` / `expand_known` / `expand_todo` 让标签页恢复后精确快进。
- **计费**：`probe` 免费；`page`/`expand`/`sub` 每步 1 点数（步前扣费），本步 0 条自动返还；节点/接口异常导致步失败返还本步；`unavailable` 不返还。
- **评论 12 键**：`cid`（字符串）、`text`、`image_urls[]`、`digg_count`(int)、`ip_label`、`reply_comment_total`(int)、`create_time`(秒 int)、`user{uid,sec_uid,nickname,unique_id}`（`sec_uid` 与 `unique_id` 均为 username）、`stick_position`、`author_digged`、`reply_to_cid`（直接回复主楼或上级时为空串或父楼 ID）、`sub_comments[]`。落库 `th_comments`（uk `user_id,post_id,cid`）与关联表 `th_comment_session_items`。
- **空闲回收**：会话空闲超过租约（默认 180s 阈值扫描）服务端会自动过期并发送 `end` 让节点关闭标签页（`end` 不回 callback），请及时 `finish` 或导出。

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

所有会访问后端 API 的命令必须携带 `--skill-name th-comments` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`）。IP 由服务端自动获取，无需传递。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name th-comments --ai-entry claude-code`。
