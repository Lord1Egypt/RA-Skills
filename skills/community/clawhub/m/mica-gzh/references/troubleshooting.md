# 常见问题排查

报错是面向用户的中文提示，直接包含原因、解决方案与文档链接。先按文案对号入座，清晰转述给用户即可。

## 接入阶段

<!-- mica:auth:start -->
- **看不到工具**：<!-- mica:manual:start -->MCP 没配好。核对地址<!-- mica:manual:end --> `https://mica-api.krmeow.com/mcp`、传输方式 Streamable HTTP、请求头 `Authorization: Bearer <API key>`；改完重启客户端。
- **401 / 未授权类提示**：OAuth 连接先在客户端重新授权；手动 API Key 配置则检查 key 是否填错或已被吊销，去米卡控制台「API Key 管理」确认，必要时新建一把并更新客户端配置。不要让用户把 key 发到对话里核对。
- **切号后异常或客户端报 `405`**：米卡 MCP 为无状态 Streamable HTTP（不下发也不校验 `Mcp-Session-Id`，`GET`/`DELETE` 返回 `405`）。切号后直接重新完成 OAuth 授权即可，无需重启客户端清会话。
<!-- mica:auth:end -->
- **还没有可用的默认公众号**：控制台里没绑定公众号，或绑定了但没设默认。去「公众号管理」扫码绑定并设默认，或先调 `list_accounts` 获取可用 `name` 传入 `account`。

## 公众号绑定与权限

- **授权失效（`auth_expired`）**：用户可能在微信后台撤销了授权或授权过期。引导前往 https://mica.krmeow.com/console/accounts 点击对应公众号的「重新授权」。
- **缺少素材管理权限（`missing_material`）**：扫码授权时未勾选「素材管理」。引导去控制台重新扫码并勾选「素材管理」；需接口发布时同时勾选「群发与通知」。
- **超出套餐上限（`plan_limited`）**：绑定数超过当前套餐可用名额（默认号优先，其余按绑定顺序分配）。引导在控制台把要用的号设为默认，或前往 https://mica.krmeow.com/pricing 升级套餐（订阅到期立即恢复 Free，无宽限期）。
- **公众号名称对不上**：`account` 参数填的是 `list_accounts` 返回的 `name`（控制台里的简称）。拿不准先调 `list_accounts` 核对。
- **旧版手动绑定提醒**：存稿成功后若返回迁移提醒，提示用户去「公众号管理」原地点击「扫码授权」完成迁移，无需删除旧号或配置 IP 白名单。

## 传图与生图

- **直传地址过期/已使用**：`upload_url` 10 分钟有效、只能用一次。重新调用 `create_image_upload` 或 `upload_material` 申请新地址，不要重试旧地址。
- **图片格式被拒**：正文图只收 jpg/png，封面收 bmp/png/jpg/gif。webp 等格式先转 jpg/png 再直传。
- **正文图片发出去不见了**：正文里混了外链图片，微信会过滤。所有图片先 `create_image_upload(purpose=article_image)` 直传，换成 mmbiz URL 再组装正文。
- **封面不显示/被裁**：封面用横版图，走 `purpose=cover`；不要拿正文图凑 `thumb_media_id`。
- **AI 生图失败或超时**：超时先用 `generation_id` 调 `get_image_generation` 查结果，不要重复提交。确认 `status=failed` 时不扣张数，把返回的失败原因转告用户后再改提示词或稍后重试。
- **触发并发限流**：同一用户的所有 API Key 与 OAuth 授权共享 **8 个 MCP 并发**。批量传图/生图/建草稿时串行或控制并发数，稍等重试。

## 建草稿与额度

- **标题/摘要/作者超长**：标题 ≤ 32 字、摘要 ≤ 120 字、作者 ≤ 16 字。先跑 `scripts/check_draft.py` 预检再调 `add_draft`。
- **正文超限**：< 2 万字符且 < 1MB。超长拆系列，不要硬塞；HTML 模式先跑 `scripts/check_html.py`。
- **草稿或配图额度用完**：Free 按北京时间自然月重置；Plus/Pro/Ultra 自开通日起按月重置（无每日配图上限）。配图包有效期 365 天，到期后仍可用。引导去 https://mica.krmeow.com/console/subscription 加购配图包或升级套餐。
- **建了两篇一样的草稿**：没带 `idempotency_key` 且两次内容有细微差别，去重没命中。以后固定带幂等键（如 slug 加日期）；多余的那篇用 `list_drafts` 核对 `media_id` 后 `delete_draft` 删掉（先和用户确认）。改稿一律 `update_draft` 原地覆盖，不要新建。
- **连接断开不知道建没建**：带同一个 `idempotency_key` 重试，10 分钟内只建一篇。

## 发布

- **提交发布被拒绝（权限类 / `can_publish=false`）**：个人/未认证号不能用接口发布，或扫码未勾选「群发与通知」。不要重试；说明停在草稿箱，可去微信后台手动群发，或重新扫码补授群发权限。
- **状态一直处理中（`publish_status=1`）**：发布是异步的，隔一会儿用 `get_publish_status` 再查，不要重复 `submit_publish`。
- **发布了但想改**：已发布文章改不了正文。只能删掉重发或发更正，动手前先跟用户确认。
