# 平台约束（2026-12 实测）

| 项 | 约束 | 证据 |
|---|---|---|
| 气泡 | 一帖一颗，取正文第一个 location span | 12-25 发布回读：主地点=白草畔 |
| 图片 | 单帖 5 张实测通过 | 12-25 两帖均 5 图 |
| 正文字数 | 上限 5 万字符；2.2–3 万正常 | verify 输出 |
| 限流 | 约 10 篇/小时 | 发布端 429 提示 |
| 编辑 | 编辑接口 403「暂未开放」 | 12-18 实测，改稿只能删旧重发 |
| 会话 | 约 6 天过期，需重登 | CLI 提示 sessionMaxAgeDays=6 |
| 登录目录 | `POWPOW_STATE_DIR`，默认 `~/.powpow` | 沙箱 EPERM 时改指向工作区 |
| 评论 | `POST /api/posts/<id>/comments {"content":...}` 带 JWT | 12-25 实测 200，非本技能范围 |
| 白名单 | DOMPurify：p/br/span/strong/em/img/a/ul/ol/li/h1-h6/blockquote/pre/code/div | 前端过滤规则 |
| 段落 | 纯换行会被合并，必须 `<p>` | 12-18 长文实测 |
| 删除 | `delete-post.js <id>`，删后链接 404 | 12-25 实测 |