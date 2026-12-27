---
name: free-api-pdf
display_name: free-api PDF 工具箱
display_name_en: free-api PDF Tools
description: 调用 free-api PDF MCP（合并、拆分、压缩、旋转、PDF 转文本/RTF/Word/ODT/图片、加文字水印、加密码与权限、移除密码、额度查询）。需要 02 网站登录 Bearer JWT，与网页共享日额度与共享额度包；支持公网/OSS URL 或 Base64 输入，产物走带 TTL 的签名下载链接/本地临时文件。触发词：PDF 合并、PDF 拆分、PDF 压缩、PDF 旋转、PDF 转 Word、PDF 转文本、PDF 转图片、PDF 水印、PDF 加密、PDF 解密、移除 PDF 密码、PDF 额度。
description_zh: 11 个 PDF MCP 工具：合并/拆分/压缩/旋转/转换/水印/加解密/额度查询；需要免费 API 登录令牌，复用网页额度。
description_en: 11 PDF MCP tools (merge, split, compress, rotate, convert, watermark, protect/unprotect, quota) backed by free-api.
version: 0.1.0
author: aiconvg
allowed-tools: "merge_pdfs, split_pdf, compress_pdf, rotate_pdf, convert_pdf_to_text, convert_pdf_to_word, convert_pdf_to_images, watermark_pdf, protect_pdf, unprotect_pdf, get_quota"
examples_zh:
  - "把这两个 PDF 合并成一个，按文件名排序并生成书签"
  - "把这份 PDF 的第 1-3 页转成 150 DPI 的 PNG 图片"
  - "把这个 PDF 压缩到大约 1MB，并转成灰度"
  - "给这份 PDF 每一页加“内部资料”斜向水印"
  - "把这个 PDF 转成可编辑的 Word 文档"
  - "查询今天 PDF 工具箱还剩多少次额度"
examples_en:
  - "Merge these two PDFs sorted by filename with bookmarks."
  - "Convert pages 1-3 of this PDF into 150 DPI PNG images."
  - "Compress this PDF to about 1MB in grayscale."
  - "Add a diagonal 'Internal Use' watermark to every page."
  - "Convert this PDF to an editable Word document."
  - "Check remaining quota for the PDF toolbox."
---

# free-api PDF 工具箱 MCP

本技能调用独立 MCP 服务 `free-api-pdf-mcp`（stdio 或 Streamable HTTP），把工具广场 PDF 工具箱能力做成 11 个结构化工具。所有工具一次调用返回一个 JSON，失败返回 `isError: true` 和 `[错误码] 消息`。

## 前置条件（必须先确认）

- 需要一个 **02 网站登录 Bearer JWT**（登录 `https://www.free-api.aiconvg.xin` 后的登录令牌），不是 API Key、不是页面 Cookie，也不是 `/api/pdf-gate/session` Cookie。
  - stdio：环境变量 `FREE_API_TOKEN`。
  - HTTP：请求头 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token: <jwt>`。
- 默认不带令牌返回 `[AUTH_REQUIRED]`，无效令牌返回 `[AUTH_INVALID]`；本服务在调用前用只读额度接口校验 `identity === "u"`，**不会静默降级成游客**。
- 仅在本机自用且明确接受“所有调用共用出口 IP 游客额度”时，部署者才可设置 `MCP_ALLOW_GUEST=1`。
- **不要把令牌贴到对话、日志或仓库里**；提示用户在客户端环境变量/请求头里配置，不要要求发到聊天中。
- 用户未配置令牌时先说明；不要代持 Cookie 或绕过门卫。

## 工具选择

| 用户意图 | 调用工具 |
|---|---|
| 合并多个 PDF | `merge_pdfs`（2–10 个，总 ≤80MB） |
| 拆分页面 | `split_pdf` |
| 压缩/优化 PDF、转灰度、目标大小 | `compress_pdf` |
| 旋转页面 | `rotate_pdf` |
| 提取文本 / 转 TXT 或 RTF | `convert_pdf_to_text` |
| 转可编辑 Word（docx）/ ODT | `convert_pdf_to_word` |
| PDF 转图片（PNG/JPEG/GIF/WebP） | `convert_pdf_to_images` |
| 添加文字水印 | `watermark_pdf` |
| 加打开密码/权限限制 | `protect_pdf` |
| 移除密码/权限限制 | `unprotect_pdf` |
| 查 PDF 当日额度与共享额度包 | `get_quota` |

**不处理 / 边界：**
- PDF OCR（扫描件文字识别）暂不在本包内，不要假装已支持；可引导使用网站页面或后续异步 OCR 能力。
- 图片合成 PDF（`images_to_pdf`）不在本包重复实现：若用户是在本地合并 JPG/PNG 为 PDF，使用 `free-api-local-tools-mcp` 的 `images_to_pdf`；不要把它错路由到 `merge_pdfs`（后者只接受 PDF 输入）。
- 不读取/不修改 PDF 其他未列出的属性；不做电子签章、证书签名、涂黑打码等未暴露能力。

## 输入文件

`file`（合并用 `files[]`）支持二选一：

```json
{ "url": "https://example.com/doc.pdf" }
```
或
```json
{ "base64": "data:application/pdf;base64,JVBERi0xLjQK..." }
```

- `url`：公网 URL 或 OSS 签名 URL；服务端拉取，已做 SSRF 防护（拒绝本机/私网/云元数据地址，重定向逐跳校验）。公网 OSS 链接常见为带 `?Expires=...&Signature=...` 的签名 URL，直接传入即可。
- `base64`：标准 Base64 或 Data URL；可附 `filename`。
- 单 PDF ≤60MB；输入前 1024 字节内必须含 `%PDF-`，否则 `INVALID_PARAM` 且不扣额度。
- 合并总大小 ≤80MB、2–10 个文件。

## 常用调用示例（JSON 参数）

```json
// merge_pdfs：按文件名排序 + 生成书签
{
  "files": [
    { "url": "https://example.com/a.pdf" },
    { "url": "https://example.com/b.pdf" }
  ],
  "sort_type": "byFileName",
  "generate_bookmarks": true
}
```

```json
// split_pdf：每页拆开（输出 ZIP）
{ "file": { "url": "https://example.com/doc.pdf" }, "page_numbers": "all" }
```

```json
// compress_pdf：压缩到约 1MB，灰度
{
  "file": { "url": "https://example.com/doc.pdf" },
  "expected_output_size": "1MB",
  "grayscale": true
}
```

```json
// convert_pdf_to_text
{ "file": { "url": "https://example.com/doc.pdf" }, "output_format": "txt" }
```

```json
// convert_pdf_to_word
{ "file": { "url": "https://example.com/doc.pdf" }, "output_format": "docx" }
```

```json
// convert_pdf_to_images：1-3 页转 PNG，150 DPI
{
  "file": { "url": "https://example.com/doc.pdf" },
  "image_format": "png",
  "dpi": 150,
  "page_numbers": "1-3",
  "single_or_multiple": "multiple"
}
```

```json
// watermark_pdf：中文水印自动选 chinese 字体
{
  "file": { "url": "https://example.com/doc.pdf" },
  "text": "内部资料",
  "rotation": 45,
  "opacity": 0.4
}
```

```json
// protect_pdf：至少提供 password/owner_password 之一
{
  "file": { "url": "https://example.com/doc.pdf" },
  "password": "<打开密码>",
  "owner_password": "<权限密码>",
  "prevent_printing": true,
  "prevent_modify": true
}
```

```json
// unprotect_pdf：默认移除所有限制
{ "file": { "url": "https://example.com/encrypted.pdf" }, "password": "<打开密码>" }
```

```json
// get_quota
{}
```

## 产物处理

成功结果 JSON 中通常含 `input`/`inputs`、`options`、`output`（部分工具含 `text`、`text_truncated`）：

- HTTP 模式：`output.download_url` 是带 TTL 的签名下载链接（默认 1 小时）；过期/篡改返回 404/403；不要永久缓存链接。
- stdio 模式：`output.file_path` 是本地临时文件路径；小文件（默认 ≤256KB）还有 `output.base64`。
- 产物元数据包含 `artifact_id`、`filename`、`mime`、`bytes`、`sha256`、`expires_at`。
- 输出可能是 ZIP（如 `split_pdf` 全部页面、`convert_pdf_to_images` 多页），不要假定所有结果都是单个 PDF/图片。
- `convert_pdf_to_text` 的 `txt` 格式若内容 ≤50 万字符，JSON 的 `text` 字段直接含文本；超过则截断并 `text_truncated: true`，完整文本在产物中。
- 不要把 PDF 密码回显到聊天或日志；工具返回不会回显密码。

## 额度与错误

- 所有处理类工具计 1 次 PDF 工具箱日额度，与网页共享；`get_quota` 不计次。登录用户日额度用尽后由 02 自动扣共享额度包。
- 门卫在请求入口计次，Stirling 处理失败/5xx 通常不返还；本地参数/非 PDF/SSRF 拦截在请求上游前完成，不扣额度。
- 常见错误码处理：
  - `AUTH_REQUIRED` / `AUTH_INVALID`：提示配置/更新登录令牌；不要降级游客（除非明确开启 `MCP_ALLOW_GUEST=1`）。
  - `QUOTA_EXCEEDED`：说明今日额度或共享额度包已用尽，可登录后积分兑换当日额度包/升级/次日再试。
  - `PAYLOAD_TOO_LARGE`：缩小文件；合并时减少数量或总大小；转换图片时降低 DPI/页数。
  - `INVALID_PARAM`：检查 PDF 魔数、参数范围、密码是否提供；不要盲目重试浪费额度。
  - `URL_NOT_ALLOWED` / `FILE_FETCH_FAILED`：换公网 HTTPS/OSS 签名链接或 Base64，不绕过 SSRF 防护。
  - `SERVICE_UNAVAILABLE` / `UPSTREAM_ERROR`：稍后重试并说明上游暂时异常。
- 文件密码是敏感信息：如需用户在客户端传入，提醒不要在公开对话/日志留存；工具不会写入日志，但模型上下文中的明文仍由用户自行控制。

## 连接配置

stdio：

```json
{
  "mcpServers": {
    "free-api-pdf": {
      "command": "npx",
      "args": ["-y", "free-api-pdf-mcp"],
      "env": { "MCP_TRANSPORT": "stdio", "FREE_API_TOKEN": "<jwt>", "LOG_LEVEL": "error" }
    }
  }
}
```

HTTP 模式：`POST http://127.0.0.1:8423/mcp`（Streamable HTTP），公网托管端点为 `https://www.free-api.aiconvg.xin/mcp/pdf`；请求头带 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token`。本地默认仅监听回环，自托管公网部署需置于 HTTPS 反代之后。

## 边界与风险

- 同步处理超时 300 秒，超大 PDF/大量页数可能超时或内存占用高；必要时建议拆分/降低 DPI/改用网页版。
- 本服务不修改 02 生产服务、nginx、门卫与现有 13 个托管 MCP 工具。
- 产物是临时文件（默认 TTL 3600 秒），过期后需重新调用生成。
