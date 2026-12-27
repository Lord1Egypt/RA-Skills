---
name: free-api-image
display_name: free-api 图片处理
display_name_en: free-api Image Tools
description: 调用 free-api 图片 MCP（图片转换/压缩/缩放/加水印、去背景、证件照制作、额度查询）。需要 02 网站登录 Bearer JWT，与网页共享日额度与共享额度包；支持公网/OSS URL 或 Base64 输入，产物走带 TTL 的签名下载链接/本地临时文件。触发词：图片转换、图片压缩、图片改尺寸、图片加水印、去背景、抠图、透明底 PNG、证件照、证件照制作、图片额度。
description_zh: 4 个图片 MCP 工具：process_image、remove_background、make_id_photo、get_quota；需要免费 API 登录令牌，复用网页额度。
description_en: 4 image MCP tools (convert/compress/resize/watermark, remove background, ID photo, quota) backed by free-api.
version: 0.1.0
author: aiconvg
allowed-tools: "process_image, remove_background, make_id_photo, get_quota"
examples_zh:
  - "把这张 PNG 压成 60 质量的 WebP，最大宽度 1600"
  - "给这张产品图右下角加半透明文字水印"
  - "把这张人像去背景，输出透明底 PNG"
  - "把这张正面人像做成 295×413 透明底证件照"
  - "查一下今天图片处理和去背景还剩多少额度"
examples_en:
  - "Convert this PNG to WebP at quality 60, max width 1600."
  - "Add a semi-transparent text watermark to the bottom-right corner."
  - "Remove the background from this portrait and output a transparent PNG."
  - "Make a 295x413 transparent ID photo from this portrait."
  - "Check remaining quota for image processing and background removal."
---

# free-api 图片处理 MCP

本技能调用独立 MCP 服务 `free-api-image-mcp`（stdio 或 Streamable HTTP），把工具广场的图片能力做成 4 个结构化工具。所有工具一次调用返回一个 JSON，失败返回 `isError: true` 和 `[错误码] 消息`。

## 前置条件（必须先确认）

- 需要一个 **02 网站登录 Bearer JWT**（登录 `https://www.free-api.aiconvg.xin` 后的登录令牌），不是 API Key、不是 Cookie。
  - stdio：设置环境变量 `FREE_API_TOKEN`。
  - HTTP：请求头 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token: <jwt>`。
- 默认不带令牌会返回 `[AUTH_REQUIRED]`，无效令牌返回 `[AUTH_INVALID]`，**不会降级为游客**。
- 仅在用户明确接受本机共用出口 IP 游客额度时，部署者才可设置 `MCP_ALLOW_GUEST=1`。
- **不要把令牌贴到对话、日志或仓库里**；不要让用户把令牌发到聊天中，提示其在客户端环境变量/请求头里配置。
- 用户未配置令牌时，先说明需要配置令牌，无法完成调用；不要伪造结果或改用网页 Cookie。

## 工具选择

| 用户意图 | 调用工具 |
|---|---|
| 格式转换（JPG/PNG/WebP/AVIF）、压质量、限制最大宽高、加文字水印 | `process_image` |
| 去背景/抠图/透明底 PNG | `remove_background` |
| 证件照制作（透明底标准照/高清照） | `make_id_photo` |
| 查图片能力剩余额度/共享额度包余额 | `get_quota` |

**不处理**：图片 OCR 文字识别（走现有免费 API 托管 MCP 的 OCR 工具，不要用本服务假装识别文字）；不读取/篡改 EXIF（走 `free-api-local-tools-mcp` 的 `read_exif`）。

## 输入文件

`file` 支持二选一：

```json
{ "url": "https://example.com/photo.png" }
```
或
```json
{ "base64": "data:image/png;base64,iVBORw0KGgo..." }
```

- `url`：公网 URL 或 OSS 签名 URL；服务端拉取，已做 SSRF 防护（拒绝本机/私网/云元数据地址，重定向逐跳校验）。
- `base64`：标准 Base64 或 Data URL。
- 可选 `filename`（含扩展名）用于上游判断和产物命名。
- 单文件 ≤20MB；支持 PNG/JPG/WebP/GIF/TIFF/AVIF/HEIC/BMP；非法/非图片输入返回 `INVALID_PARAM` 且不扣额度。
- 如果用户只给了本地文件路径且客户端能读文件，可由客户端读成 Base64；不要凭空编造 URL。

## 调用示例（JSON 参数）

```json
// process_image：转 WebP、质量 70、最大宽 1600、右下角水印
{
  "file": { "url": "https://example.com/photo.png", "filename": "photo.png" },
  "format": "webp",
  "quality": 70,
  "max_width": 1600,
  "watermark": "© example",
  "position": "bottom-right",
  "opacity": 0.55
}
```

```json
// remove_background
{ "file": { "base64": "<base64-or-data-url>" } }
```

```json
// make_id_photo：一寸透明底证件照（含高清版）
{
  "file": { "base64": "<base64-or-data-url>" },
  "width": 295,
  "height": 413,
  "hd": true,
  "dpi": 300
}
```

```json
// get_quota
{ "capability": "rembg" }
```

`get_quota` 的 `capability` 可为 `img`、`rembg`、`idphoto`。

## 产物处理

成功结果 JSON 中包含 `output`（或 `standard` / `hd`）产物对象：

- HTTP 模式：`output.download_url` 是带 TTL 的签名下载链接（默认 1 小时），用 HTTP 下载后把文件交给用户/后续工具；过期/篡改返回 404/403。不要缓存链接永久使用。
- stdio 模式：`output.file_path` 是本地临时文件路径；小文件（默认 ≤256KB）还会带 `output.base64`。
- 产物元数据还有 `artifact_id`、`filename`、`mime`、`bytes`、`sha256`、`expires_at`。
- 返回结果需如实转述：如上游未生成高清版，`hd` 字段可能不出现。

## 额度与错误

- 与网页共享日额度及共享额度包；`process_image` 耗 `img` 额度，`remove_background` 耗 `rembg`，`make_id_photo` 耗 `idphoto`，`get_quota` 不耗额度。
- 证件照处理上游失败（非 2xx，如无脸或服务异常）时门卫会自动返还本次额度；本地参数/SSRF/类型错误在请求前拦截，不扣额度。
- 常见错误码处理：
  - `NO_FACE_DETECTED`：证件照未检测到清晰人脸（或检测到多张人脸），请用户换一张正面、无遮挡的照片，不要重复盲试。
  - `AUTH_REQUIRED` / `AUTH_INVALID`：让用户配置或更新登录令牌；不要降级成游客（除非部署者明确开启 `MCP_ALLOW_GUEST=1`）。
  - `QUOTA_EXCEEDED`：说明今日额度或共享额度包已用尽，可登录后用积分兑换当日额度包、升级或改天再试。
  - `PAYLOAD_TOO_LARGE`：改用更小文件或先压缩/缩小后再调。
  - `URL_NOT_ALLOWED` / `FILE_FETCH_FAILED`：改用公网可访问 HTTPS 链接、OSS 签名链接或直接 Base64，不要尝试绕过 SSRF 防护。
  - `INVALID_PARAM`：按错误消息修正参数，不要重复盲试浪费额度。
  - `SERVICE_UNAVAILABLE` / `UPSTREAM_ERROR`：稍后重试并告知服务暂时异常。

## 连接配置

stdio：

```json
{
  "mcpServers": {
    "free-api-image": {
      "command": "npx",
      "args": ["-y", "free-api-image-mcp"],
      "env": { "MCP_TRANSPORT": "stdio", "FREE_API_TOKEN": "<jwt>", "LOG_LEVEL": "error" }
    }
  }
}
```

HTTP 模式：`POST http://127.0.0.1:8422/mcp`（Streamable HTTP），公网托管端点为 `https://www.free-api.aiconvg.xin/mcp/image`；请求头带 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token`。本地默认仅监听回环，自托管公网部署需放在 HTTPS 反代之后。

## 边界

- 本服务**不修改** 02 生产服务、nginx、门卫与现有 13 个托管 MCP 工具。
- 大图/慢请求受同步超时限制（`process_image` 120s，去背景/证件照 150s）。
- 不承诺长期保存产物；TTL 过期后需重新调用生成。
