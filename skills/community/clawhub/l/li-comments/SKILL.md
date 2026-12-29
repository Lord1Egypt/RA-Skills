---
name: li-comments
slug: li-comments
displayName: LinkedIn 评论采集
version: 1.0.0
description: 在用户明确要求采集某条 LinkedIn 帖子评论（主评论或含回复展开）时使用。分步会话制：先免费 probe 探测帖子信息与评论总数，再按步翻页/展开回复（每步 1 点数，本步 0 条返还），支持断点续等、过期结果自动收敛与免费 CSV 导出。需境外专属采集节点（插件 ≥1.44.0 并登录 LinkedIn）。
---

# LinkedIn 评论采集 Skill（li-comments）

能力名 `li_comments`（`session_kind: "li_comments"`），走**评论会话接口** `/api/v1/li/comments/sessions`，**不走** `/platform/tasks` 整单任务。
插件协议中**不存在** `li_comments_task` 整单事件。Web 操作页：`/li-comment-sessions.html`。

## 合规与使用边界（AI 必须遵守）

1. **按需、由用户发起**：只在用户明确给出 LinkedIn 帖子链接并要求采集评论时调用。
2. **建会话前先确认子评论范围**：默认 `mode=main` 只翻主评论。若用户需要回复展开，加 `--with-subs`（`mode=both`）或 `--mode sub`；开启 `expand`/`sub` 前**先询问用户**（每步各 1 点）。
3. **内嵌预览回复说明**：插件回传主评论时内嵌的预览回复 `sub_comments` 会随主评论一并落库保存（不单独计步）；汇报时以 `mains_collected`（主评论）与 `subs_collected`（子回复）为准。
4. **遇到 3006 会话结束不要慌**：空闲租约（默认 180s）到期会话过期但已采数据保留。CLI 会自动收敛已采结果（预览 + 自动导出 CSV）塞进错误 JSON 的 `data` 并退出码 5，请如实交付用户，不要盲目重建重采。

## 调用流程与 CLI 用法

```bash
node cli.js start --url "https://www.linkedin.com/feed/update/urn:li:activity:7123456789012345678/" --skill-name li-comments --ai-entry <ai-entry>
node cli.js wait --session <session_id> --max-wait 240 --skill-name li-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --page --skill-name li-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --expand --root <cid> --skill-name li-comments --ai-entry <ai-entry>
node cli.js step --session <session_id> --sub --skill-name li-comments --ai-entry <ai-entry>
node cli.js status --session <session_id> --skill-name li-comments --ai-entry <ai-entry>
node cli.js comments --session <session_id> --skill-name li-comments --ai-entry <ai-entry>
node cli.js export --session <session_id> --out li_comments.csv --skill-name li-comments --ai-entry <ai-entry>
node cli.js finish --session <session_id> --skill-name li-comments --ai-entry <ai-entry>
```

## 输入与字段

- `--url` 支持 `/feed/update/urn:li:(activity|ugcPost|share):<id>/`（含百分号编码）、`/posts/<slug>-ugcPost-<id>-.../` 或 15–22 位纯数字 ID，本地归一为标准链接后提交。
- `--mode`：`main`（默认，仅主评论）/ `both`（主评论+回复展开）/ `sub`。LinkedIn 会话不支持 `sort`/`filter-type` 参数。
- 评论落库 `li_comments`（含 `cid, text, reply_to_cid, user_*` 等字段及内嵌预览回复去重）。

## 前置与计费

- Node.js ≥ 18（内置 fetch，零 npm 依赖）；未登录先 `login --link` 扫码授权。所有 API 命令必须携带 `--skill-name li-comments --ai-entry <AI工具标识>`。
- 节点插件 ≥1.44.0（`features` 含 `li_comments`），浏览器已登录 LinkedIn，管理端已设为**「境外专属」**。
- probe 免费；`page`/`expand`/`sub` 每步 1 点，本步 0 条或失败返还本步点数。stdout 只输出 JSON。
