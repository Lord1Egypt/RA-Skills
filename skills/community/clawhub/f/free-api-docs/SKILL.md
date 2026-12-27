---
name: free-api-docs
display_name: free-api 文档工具箱
display_name_en: free-api Document Tools
description: 调用 free-api 文档 MCP（文档格式互转与导出 PDF、文档转 Markdown、表格格式转换、字幕格式转换、简繁转换与中文文本清理、额度查询）。需要 02 网站登录 Bearer JWT，与网页共享日额度与共享额度包；支持公网/OSS URL 或 Base64 输入，产物走带 TTL 的签名下载链接/本地临时文件。触发词：文档格式转换、导出 PDF、Word 转 PDF、Markdown 转 PDF、转 Markdown、PDF 转 Markdown、表格转换、CSV 转 Excel、xlsx 互转、字幕转换、SRT 转 VTT、简繁转换、繁体转简体、中文清理、文档额度。
description_zh: 6 个文档 MCP 工具：convert_document、convert_to_markdown、convert_table、convert_subtitle、process_chinese_text、get_quota；需要免费 API 登录令牌，复用网页额度。
description_en: 6 document MCP tools (format conversion, to-Markdown, table/subtitle/Chinese conversion, quota) backed by free-api.
version: 0.1.0
author: aiconvg
allowed-tools: "convert_document, convert_to_markdown, convert_table, convert_subtitle, process_chinese_text, get_quota"
examples_zh:
  - "把这份 Markdown 转成中文排版正常的 PDF"
  - "把这个 Word 文档转成 Markdown 并保留标题"
  - "把这个 CSV 转成 Excel，工作表名设为汇总"
  - "把这个 SRT 字幕转成 VTT，时间轴整体延后 1.5 秒"
  - "把这段简体中文转成台湾正体并清理空行"
  - "查一下今天转 Markdown 还剩多少额度"
examples_en:
  - "Convert this Markdown file to a PDF with proper Chinese fonts."
  - "Turn this Word document into Markdown."
  - "Convert this CSV to XLSX with sheet name Summary."
  - "Convert this SRT subtitle to VTT shifted by 1.5 seconds."
  - "Convert Simplified Chinese to Traditional Chinese and remove empty lines."
  - "Check remaining quota for Markdown conversion."
---

# free-api 文档工具箱 MCP

本技能调用独立 MCP 服务 `free-api-docs-mcp`（stdio 或 Streamable HTTP），把文档/表格/字幕/中文处理能力做成 6 个结构化工具。所有工具一次调用返回一个 JSON，失败返回 `isError: true` 和 `[错误码] 消息`。

## 前置条件（必须先确认）

- 需要一个 **02 网站登录 Bearer JWT**（登录 `https://www.free-api.aiconvg.xin` 后的登录令牌），不是 API Key、不是页面 Cookie，也不是 `/api/*-gate/session` Cookie。
  - stdio：设置环境变量 `FREE_API_TOKEN`。
  - HTTP：请求头 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token: <jwt>`。
- 默认不带令牌返回 `[AUTH_REQUIRED]`，无效令牌返回 `[AUTH_INVALID]`，**不会静默降级为游客**。
- 仅在用户明确接受本机共用出口 IP 游客额度时，部署者才可设置 `MCP_ALLOW_GUEST=1`。
- **不要把令牌贴到对话、日志或仓库里**；提示用户在客户端环境变量/请求头里配置，不要要求发到聊天中。
- 用户未配置令牌时先说明；不要代持 Cookie 或绕过门卫。

## 工具选择

| 用户意图 | 调用工具 |
|---|---|
| 文档格式互转：Markdown/HTML/Word(docx)/ODT/EPUB/LaTeX/RST/Org/RTF/CSV/PPTX/XLSX → PDF/DOCX/HTML/Markdown/EPUB/ODT/RTF/LaTeX/TXT | `convert_document` |
| PDF / Word / PPT / Excel / CSV / HTML 等 → Markdown（只提取文字层） | `convert_to_markdown` |
| CSV / TSV / JSON / Excel(.xlsx) / Markdown 表格互转 | `convert_table` |
| SRT / VTT / ASS / LRC / TXT 字幕互转、时间轴偏移、去样式、断行 | `convert_subtitle` |
| 简繁/地区词转换、全半角、标点规范化、去空行、去重、统计 | `process_chinese_text` |
| 查任一文档能力日额度与共享额度包余额 | `get_quota` |

**不处理 / 边界：**
- 扫描件/图片型 PDF 的 OCR 不在本包内（`convert_to_markdown` 只提取文字层）；需要文字识别请走 OCR 能力。
- PDF 压缩/合并/拆分/旋转/水印/加解密走 PDF MCP（`free-api-pdf-mcp`），不要用 `convert_document` 假装支持。
- `convert_document` 是轻量排版转换（Weavon），不承诺 Word 原版排版保真；复杂排版可提示用户检查结果。
- `doc` 的 diff/chunk/lint 端点当前未封装；本包不提供这些能力。

## 输入文件

`file` 支持二选一：

```json
{ "url": "https://example.com/report.docx" }
```
或
```json
{ "base64": "data:application/pdf;base64,JVBERi0xLjQK..." }
```

- `url`：公网 URL 或 OSS 签名 URL；服务端拉取，已做 SSRF 防护（拒绝本机/私网/云元数据地址，重定向逐跳校验）。
- `base64`：标准 Base64 或 Data URL；可附 `filename`。**强烈建议带正确扩展名**（如 `.docx`/`.pdf`/`.csv`/`.srt`/`.txt`），供格式识别、上游扩展名校验与产物命名。
- 输入上限：`convert_document` ≤16MB、`convert_to_markdown` ≤20MB、`convert_table` ≤5MB、`convert_subtitle` ≤2MB、`process_chinese_text` ≤2MB。
- 如果用户只给了本地文件路径且客户端能读文件，可由客户端读成 Base64；不要凭空编造 URL。

## 常用调用示例（JSON 参数）

```json
// convert_document：Markdown → PDF
{
  "file": { "url": "https://example.com/note.md", "filename": "note.md" },
  "from": "markdown",
  "to": "pdf"
}
```

```json
// convert_document：Markdown → 独立 HTML
{
  "file": { "base64": "<base64>", "filename": "note.md" },
  "to": "html",
  "standalone": true
}
```

```json
// convert_to_markdown
{ "file": { "url": "https://example.com/report.pdf", "filename": "report.pdf" } }
```

```json
// convert_table：CSV → XLSX，工作表名“汇总”
{
  "file": { "base64": "<base64>", "filename": "data.csv" },
  "from": "auto",
  "to": "xlsx",
  "header": true,
  "sheet_name": "汇总"
}
```

```json
// convert_subtitle：SRT → VTT，延后 1.5 秒
{
  "file": { "base64": "<base64>", "filename": "a.srt" },
  "from": "auto",
  "to": "vtt",
  "offset": 1.5,
  "strip": true
}
```

```json
// process_chinese_text：简转台正体（含地区词）+ 去空行
{
  "file": { "base64": "<base64>", "filename": "text.txt" },
  "convert": "cn2twp",
  "punct": "cn",
  "trim": true,
  "remove_empty": true,
  "dedupe": true
}
```

```json
// get_quota
{ "capability": "md" }
```

`get_quota` 的 `capability` 可为 `doc`、`md`、`table`、`sub`、`zh`。

## 产物处理

成功结果 JSON 中包含 `output` 产物对象；文本类工具还直接返回 `markdown` 或 `content`：

- HTTP 模式：`output.download_url` 是带 TTL 的签名下载链接（默认 1 小时），用 HTTP 下载后把文件交给用户/后续工具；过期/篡改返回 404/403；不要永久缓存链接。
- stdio 模式：`output.file_path` 是本地临时文件路径；小文件（默认 ≤256KB）还会带 `output.base64`。
- 产物元数据有 `artifact_id`、`filename`、`mime`、`bytes`、`sha256`、`expires_at`。
- 若 `markdown_truncated` / `content_truncated` 为 `true`，内联文本只保留前 50 万字符；需要全文就读取/下载 `output` 产物（`.md` / `.json` / `.csv` / `.vtt` / `.txt` 等）。
- `convert_table` 的 `to=xlsx` 返回二进制产物（`output.mime` 为 spreadsheetml，文件名 `.xlsx`），并附 `rows`/`total_rows`/`columns`/`sheet`；不会内联文本。

## 额度与错误

- 与网页共享日额度及共享额度包（当前参考：doc/md/table/sub/zh 游客 10 / 登录 50 / 付费 200，具体以 02 实际配置为准）；各能力单独计次，登录用户日额度用尽后自动扣共享额度包；`get_quota` 不耗额度。
- 门卫在请求入口计次，上游 4xx/5xx/超时通常不返还；本地参数/SSRF/入参校验错误在请求上游前拦截，不扣额度。
- 常见错误码处理：
  - `AUTH_REQUIRED` / `AUTH_INVALID`：提示用户配置或更新登录令牌；不要降级成游客（除非部署者明确开启 `MCP_ALLOW_GUEST=1`）。
  - `QUOTA_EXCEEDED`：说明今日额度或共享额度包已用尽，可登录后用积分兑换当日额度包、升级或次日再试。
  - `PAYLOAD_TOO_LARGE`：改用更小文件/降低内容量后再试。
  - `INVALID_PARAM`：常见于不支持的扩展名/格式、文档无法解析、加密文档、参数越界；按错误消息修正，不要盲目重试浪费额度。
  - `URL_NOT_ALLOWED` / `FILE_FETCH_FAILED`：改用公网可访问 HTTPS/OSS 签名链接或直接 Base64，不要尝试绕过 SSRF 防护。
  - `SERVICE_UNAVAILABLE` / `UPSTREAM_ERROR`：稍后重试并告知服务暂时异常。

## 连接配置

stdio：

```json
{
  "mcpServers": {
    "free-api-docs": {
      "command": "npx",
      "args": ["-y", "free-api-docs-mcp"],
      "env": { "MCP_TRANSPORT": "stdio", "FREE_API_TOKEN": "<jwt>", "LOG_LEVEL": "error" }
    }
  }
}
```

HTTP 模式：`POST http://127.0.0.1:8424/mcp`（Streamable HTTP），公网托管端点为 `https://www.free-api.aiconvg.xin/mcp/docs`；请求头带 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token`。本地默认仅监听回环，自托管公网部署需放在 HTTPS 反代之后。

## 边界

- 本服务**不修改** 02 生产服务、nginx、门卫与现有 13 个托管 MCP 工具。
- 同步处理超时 60–120 秒；大文件/复杂 Office 文档可能较慢或排版有差异。
- 不承诺长期保存产物；TTL 过期后需重新调用生成。
