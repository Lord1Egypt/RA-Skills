# 米卡 MCP 工具参考

<!-- mica:transport:start -->
端点 `https://mica-api.krmeow.com/mcp`，无状态 Streamable HTTP（不下发也不校验 `Mcp-Session-Id`，`GET`/`DELETE` 返回 `405`）。主流客户端推荐通过 OAuth 2.1 一键授权接入，CLI 或自定义客户端使用请求头 `Authorization: Bearer <API key>`。<!-- mica:transport:end -->所有工具的 `account` 参数都是公众号名称（`list_accounts` 返回的 `name`），留空用默认公众号；只能操作自己名下的公众号，同一用户的所有 API Key 与 OAuth 授权共享 **8 个并发名额**。

## list_accounts

列出当前米卡账号绑定的全部公众号、默认号、状态与发布权限，无需参数。

返回 `accounts` 数组，每项包含：`name`（后续工具 `account` 参数使用它）、`is_default`、`status`、`can_publish`。

- `status` 取值：
  - `active`：正常可用
  - `plan_limited`：超出当前套餐可用公众号数量上限（默认号优先，其余按绑定顺序分配），需设默认或升级套餐
  - `disabled`：已在控制台停用
  - `auth_expired`：授权失效，需在控制台重新扫码授权
  - `missing_material`：扫码时未授予「素材管理」权限，需重新扫码补授权
- `can_publish`：`true` 仅表示米卡允许提交发布请求（扫码已勾「群发与通知」或旧版绑定），实际发布资格仍由微信判定。

## create_image_upload

签发一次性图片直传地址。图片字节走 HTTP 直传，不进工具参数。

| 参数 | 必填 | 说明 |
|---|---|---|
| `purpose` | 是 | `cover` 封面（直传后返回 `media_id`，给 `add_draft` 的 `thumb_media_id`）；`article_image` 正文图（返回 mmbiz URL，写回正文） |
| `account` | 否 | 公众号名称，留空默认 |

图片格式：正文图只收 jpg/png，封面收 bmp/png/jpg/gif，webp 等格式先转 jpg/png。返回 `upload_url`：10 分钟有效、只能用一次。用 `scripts/upload_image.py <upload_url> <文件>` 或 `curl -F media=@文件 <upload_url>` 直传，响应 JSON 即结果。过期或已用就重新申请，不要原样重试旧地址。

## add_draft

建单篇图文草稿，进草稿箱，不等于发布。

| 参数 | 必填 | 说明 |
|---|---|---|
| `title` | 条件必填 | ≤ 32 字。用 `content_markdown` 且标题留空时，取 Markdown 开头的一级标题或 frontmatter 的 `title`；用 `content_html` 时必填 |
| `theme` | 否 | 排版主题 id，只对 `content_markdown` 生效：`default`/`ocean`/`warm`/`forest`/`mono`，留空 `default` |
| `thumb_media_id` | 是 | 封面 `media_id`，来自 `create_image_upload(purpose=cover)` 直传结果或封面生图结果 |
| `content_markdown` | 二选一 | Markdown 正文，米卡侧转行内样式 HTML |
| `content_html` | 二选一 | 微信兼容 HTML（全内联 style），排版段产物 |
| `author` | 否 | ≤ 16 字 |
| `digest` | 否 | 摘要 ≤ 120 字，不填微信截正文前 54 字 |
| `content_source_url` | 否 | 「阅读原文」链接 ≤ 1KB |
| `need_open_comment` | 否 | 是否打开留言。服务端不传默认关，要开必须显式传 `true` |
| `only_fans_can_comment` | 否 | 仅粉丝可留言（需同时打开留言） |
| `idempotency_key` | 否 | 幂等键：同公众号 10 分钟内同键只建一篇、返回同一篇；不传按标题正文自动去重 |
| `account` | 否 | 公众号名称，留空默认 |

正文 < 2 万字符且 < 1MB。正文图片必须是 mmbiz URL，外链图片会被微信过滤。返回草稿 `media_id`，记下来给用户确认和后续发布用。若目标号为旧版手动绑定，当天首次存稿成功响应还会附带扫码迁移提醒，请转告用户。

## update_draft

原地覆盖修改一篇已有草稿，改稿用这个，不要新建。参数同 `add_draft` 外加 `media_id`（必填）和 `index`（多图文第几篇，第一篇 `0`，单篇不传）。全量覆盖：没传的可选字段会被清空，最终版要完整重发。

## delete_draft

删除一篇草稿，参数 `media_id`。不可撤销，调用前和用户确认删的是哪一篇；拿不准先 `list_drafts` 核对。

## list_drafts

列草稿箱：`offset`（默认 `0`）、`count`（默认 `20`，最多 `20`）、`include_content`（默认不返回正文；打开会返回全文，多篇时很占上下文，只在确实需要时开）。返回 `total_count` 与 `item` 数组（`media_id`、标题、更新时间等）。

## get_draft

按 `media_id` 取草稿完整内容（`news_item` 数组）。改稿前回查、建完自校验用这个。

## list_themes

列出 Markdown 排版主题（id、名称、适合调性、预览链接 https://mica.krmeow.com/themes ）。`add_draft`/`update_draft` 传 `theme` 选用：`default` 简约（默认）、`ocean` 深蓝（科技/产品）、`warm` 暖橙（生活/故事）、`forest` 墨绿（人文/长文）、`mono` 黑白（观点/极简）。只对 `content_markdown` 生效；也可写在 Markdown 头部 frontmatter 的 `theme` 字段里。

## submit_publish

把草稿提交发布。参数：`media_id`（草稿）、`account`（可选，须与保存草稿时一致）。

仅企业主体认证号且具备发布权限（`can_publish=true`）可用；个人/未认证号会被微信拒绝，只能停在草稿、去后台手动群发。调用前必须有用户对定稿与目标公众号的明确确认。返回 `publish_id`，用 `get_publish_status` 回查。

## get_publish_status

查发布状态。参数：`publish_id`（`submit_publish` 返回的发布任务 id，不是草稿 `media_id`）、`account`（可选）。发布是异步的，不要因为处理中就重复 `submit_publish`。

- `publish_status` 枚举：`0` 成功、`1` 发布中、`2` 原创失败、`3` 常规失败、`4` 平台审核不通过、`5` 成功后用户删除、`6` 成功后被系统封禁。
- 成功时返回 `article_id` 和 `article_detail`（其中 `item` 的 `article_url` 是文章永久链接）；失败时 `fail_idx` 给出失败的文章序号。

## generate_image / get_image_generation

AI 生成配图并自动上传到公众号，异步两步：`generate_image` 提交后立即返回 `generation_id`（生成在后台跑几十秒，不会同步等），再用 `get_image_generation` 传 `generation_id` 约每 10 秒轮询；`status=generating` 继续等，`status=succeeded` 拿结果（正文配图 `url`、封面 `media_id`），`status=failed` 不扣张数、可按返回的失败原因改提示词或稍后重试。等太久或调用超时先查 `get_image_generation`，不要重复提交同一张图。配图优先级：用户自己的图片第一，用户本地生图工具生成的图第二（都走 `create_image_upload` 直传），都没有时才用本工具生成。

参数：`prompt`（必填，写清主体、场景、风格、色调；不要要求图里出现大段文字）、`purpose`（`article_image` 正文配图，返回 mmbiz URL 写进正文；`cover` 封面图，返回 `media_id` 做 `thumb_media_id`；留空按正文配图）、`size`（`landscape` 横图 / `square` 方图 / `portrait` 竖图；留空封面横图、正文方图）、`reference_media_id`（可选参考图的永久素材 `media_id`，先用 `create_image_upload` `purpose=cover` 直传获得）、`account`（可选）。

每生成一张消耗 1 张 AI 配图：先扣本期套餐额度（Free 按北京时间自然月重置；Plus/Pro/Ultra 自开通日起按月重置），用完再扣最早到期的配图包（有效期 365 天，套餐和配图包均无每日配图上限）；生成失败不扣。结果不满意要重生时先改提示词，不要原样重试浪费张数。提交和轮询返回里都带剩余额度，告诉用户还剩几张。额度用完会友好报错，引导用户去控制台买配图包或升级订阅。

## upload_material / get_material

语音、视频等永久素材的上传与查询，图文发布流程一般用不到。图片不要走这里，走 `create_image_upload` 直传。

- `upload_material`：**一次性预签名直传（不再接受 base64）**。参数：`type`（`voice` / `video`）、`account`（可选）、`title` 和 `introduction`（`video` 必填）。返回 `upload_url`（10 分钟有效、只能用一次），再用 `curl -s -X POST <upload_url> -F media=@<本地文件路径>` 直传，响应 JSON 里含 `media_id`。微信官方格式与大小上限：
  - `voice` 语音：≤ 2MB 且不超过 60 秒（`mp3`/`wma`/`wav`/`amr`）
  - `video` 视频：≤ 10MB（`mp4`，需同时提供 `title` 和 `introduction`）
- `get_material`：按永久素材 `media_id`（如 `upload_material` 返回值，不是 `publish_id`）获取内容。图文返回 JSON（`news_item`），视频返回 JSON（`title`、`description`、`down_url`），图片/语音直接返回文件内容。二进制内容超过网关上限 10MB 时不会返回。

## 报错长什么样

报错是面向用户的中文提示，直接说明原因、解决方案和相关文档链接，不暴露底层错误码。按提示文案判断类别（校验/权限/额度/网络）并清晰转述给用户；常见排查见 [troubleshooting.md](troubleshooting.md)。
