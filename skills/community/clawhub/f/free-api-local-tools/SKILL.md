---
name: free-api-local-tools
display_name: free-api 本地工具箱
display_name_en: free-api Local Tools
description: 调用 free-api 本地工具箱（MCP，22 个纯本地工具）：字数统计与文本清理、文本对比、JSON/YAML/TOML/CSV/XML 互转、Base64/URL、时间戳、正则、哈希、二维码生成识别、JWT 解析验签、Cron 解析、科学计算/单位换算/程序员计算、密码生成与强度检测、图片转 PDF、EXIF 读取。全部离线计算，不需要令牌、不扣额度、不上传内容。触发词：字数统计、文本清理、文本对比、diff、格式转换、YAML、TOML、CSV、XML、Base64、URL 编码、时间戳、正则、哈希、MD5、SHA、二维码、JWT、Cron、计算器、单位换算、进制转换、密码生成、密码强度、图片转 PDF、EXIF。
description_zh: 22 个纯本地 MCP 工具，覆盖文本、格式、编码、二维码、JWT、Cron、计算器、密码、图片转 PDF 与 EXIF，无令牌、无额度、无外呼。
description_en: 22 offline MCP tools for text, data formats, codecs, QR, JWT, Cron, calculator, password, image-to-PDF, and EXIF.
version: 0.1.0
author: aiconvg
allowed-tools: "analyze_text, clean_text, diff_text, convert_data, base64_codec, url_codec, timestamp_convert, regex_test, hash_text, generate_qr, decode_qr, decode_jwt, verify_jwt, parse_cron, calculate_expression, convert_unit, programmer_convert, programmer_binary_op, generate_password, check_password_strength, images_to_pdf, read_exif"
examples_zh:
  - "统计这段文案的字数、段落数和预计朗读时间"
  - "把这段 JSON 转成 YAML，再对比修改前后的差异"
  - "解析这个 JWT 的 payload，并检查是否过期"
  - "生成一个 24 位随机密码，并检测它的强度"
  - "把这两张图片合并成一个 A4 PDF"
examples_en:
  - "Count characters and reading time for this text."
  - "Convert JSON to YAML and diff two versions."
  - "Decode this JWT and check its expiry."
  - "Generate a 24-character password and score its strength."
  - "Merge these two images into an A4 PDF."
---

# free-api 本地工具箱

对应 free-api 门户工具页里可在本机离线完成的能力，统一封装为 **独立 MCP 工具**，可接任意支持 MCP 的客户端。全部工具只做本地计算：

- **不需要令牌、不占额度、不计费**；不访问公网、不调用 02/09 生产服务。
- 输入内容只在当前进程内存中处理，不写盘、不记录入参；`verify_jwt` 不回显密钥，`check_password_strength` 不回显密码。
- 每个工具返回统一 JSON：MCP `content[0].text` 为纯 JSON，同时提供 `structuredContent`；失败返回 `isError: true` 且文本以 `[INVALID_PARAM]` 开头。
- 全部工具注解：`readOnlyHint: true`、`destructiveHint: false`、`openWorldHint: false`；仅 `generate_password` 为 `idempotentHint: false`。

## 如何调用

### 方式 A：MCP 客户端直接连接（推荐）

在客户端配置里启用本地 MCP 服务（推荐 `npx` 直接拉起已发布包）：

```json
{
  "mcpServers": {
    "free-api-local-tools": {
      "command": "npx",
      "args": ["-y", "free-api-local-tools-mcp"],
      "env": { "MCP_TRANSPORT": "stdio", "LOG_LEVEL": "error" }
    }
  }
}
```

本地源码模式（把路径替换为实际仓库路径）：

```json
{
  "mcpServers": {
    "free-api-local-tools": {
      "command": "node",
      "args": ["<path-to>/local_tools_mcp/src/index.js"],
      "env": { "MCP_TRANSPORT": "stdio", "LOG_LEVEL": "error" }
    }
  }
}
```

或先以 HTTP 方式启动（默认仅监听 `127.0.0.1:8421`）：

```bash
MCP_TRANSPORT=http node local_tools_mcp/src/index.js
# 端点：POST http://127.0.0.1:8421/mcp（Streamable HTTP，仅 POST）；GET /healthz
```

### 方式 B：零依赖 MCP 调用脚本（Node ≥ 20，仅当技能包内含 `scripts/`）

脚本默认自动用 stdio 拉起 MCP 服务；设置 `LOCAL_TOOLS_MCP_URL` 后改走 HTTP。无需安装客户端 SDK：

```bash
# 查看 22 个工具
node scripts/local-tools-mcp.mjs list

# 调用工具：第二个参数为 JSON 对象；传 '-' 表示从 stdin 读取 JSON
node scripts/local-tools-mcp.mjs call analyze_text '{"text":"你好 world"}'
node scripts/local-tools-mcp.mjs call hash_text '{"text":"hello"}'
node scripts/local-tools-mcp.mjs call convert_data '{"input":"{\"a\":1}","from":"json","to":"yaml"}'

# 走已启动的 HTTP 端点
LOCAL_TOOLS_MCP_URL=http://127.0.0.1:8421/mcp node scripts/local-tools-mcp.mjs call timestamp_convert '{"input":1700000000}'
```

## 22 个工具速查

### 文本与对比

| 工具 | 作用 | 主要参数 |
|---|---|---|
| `analyze_text` | 字数/词数/行数/段落/UTF-8 字节/阅读时长统计 | `text` |
| `clean_text` | 去首尾空白、删空行、去重、排序、合并空白、全角转半角、大小写、删标点 | `text` + 布尔/枚举选项 |
| `diff_text` | 按行/词/字符对比，返回增删统计与差异片段；可生成 unified patch | `left`, `right`, `mode?`, `includePatch?`, `leftName?`, `rightName?` |

### 开发小工具

| 工具 | 作用 | 主要参数 |
|---|---|---|
| `convert_data` | JSON/YAML/TOML/CSV/XML 校验、格式化、压缩与互转 | `input`, `from`, `to?`, `compact?` |
| `base64_codec` | UTF-8 文本标准 Base64 / Base64URL 编解码 | `text`, `action` (`encode`/`decode`), `variant?` |
| `url_codec` | encodeURIComponent 编解码 | `text`, `action` |
| `timestamp_convert` | 秒/毫秒时间戳或日期字符串互转 | `input`（字符串或数字） |
| `regex_test` | JavaScript 正则测试，返回匹配、捕获组、命名组、位置 | `pattern`, `flags?`, `text`, `limit?` |
| `hash_text` | MD5 / SHA-1 / SHA-256 / SHA-384 / SHA-512 | `text` |

### 二维码 / JWT / Cron

| 工具 | 作用 | 主要参数 |
|---|---|---|
| `generate_qr` | 把文本/URL 生成二维码（SVG 或 PNG Data URL） | `text`（≤1200 字符）, `ecc?`, `format?`, `margin?`, `size?` |
| `decode_qr` | 识别 PNG/JPEG 中的二维码 | `imageBase64`（≤10MB） |
| `decode_jwt` | 解析 header/payload/signature 与 iat/exp/nbf（**不验签**） | `token` |
| `verify_jwt` | 本地校验 HS256/384/512 或 RS/ES（公钥 JWK）签名 | `token`, `key`（HMAC 密钥或公钥 JWK JSON） |
| `parse_cron` | 解析 5/6 段 Cron，返回中文描述、字段数、未来执行时间 | `expression`, `timezone?`, `count?`, `from?` |

### 计算器与密码

| 工具 | 作用 | 主要参数 |
|---|---|---|
| `calculate_expression` | mathjs 科学计算，支持中文符号 `×÷−√π` 与角度模式 | `expression`, `angleMode?` (`rad`/`deg`) |
| `convert_unit` | 长度/重量/面积/体积/温度/数据/时间/速度单位换算 | `category`, `value`, `from`, `to` |
| `programmer_convert` | BigInt 2/8/10/16 进制互转 | `input`, `radix` |
| `programmer_binary_op` | BigInt 位运算与算术（and/or/xor/add/sub/mul/div/mod/shl/shr） | `a`, `radixA`, `b`, `radixB`, `op` |
| `generate_password` | Web Crypto 安全随机密码（长度 4–256，可排除易混字符） | `length?`, `lowercase?`, `uppercase?`, `digits?`, `symbols?`, `excludeAmbiguous?` |
| `check_password_strength` | zxcvbn-ts 中英文词典本地评分、警告、建议与破解耗时估算 | `password` |

### 图片（纯本地）

| 工具 | 作用 | 主要参数 |
|---|---|---|
| `images_to_pdf` | 多张 JPG/PNG 合并 PDF（A4 自动横竖或 fit），返回 PDF Base64 | `images: [{imageBase64, name?}]`（≤20 张，单张 ≤10MB，总计 ≤24MB）, `pageSize?`, `margin?` |
| `read_exif` | 读取 JPG/PNG/WebP/TIFF/HEIC 的 EXIF/GPS/尺寸信息 | `imageBase64`（≤30MB） |

## 使用规则

1. **先选对工具再调用**：语义独立的操作已拆成独立工具，不要用参数把互斥能力塞进一次调用（如 `generate_qr` 与 `decode_qr` 分开，`decode_jwt` 与 `verify_jwt` 分开）。
2. **大输入上限**：文本类一般 ≤50 万字符，数据格式 ≤200 万字符；`decode_qr` ≤10MB 且 ≤2500 万像素；图片/PDF 按上表上限，超限会返回 `[INVALID_PARAM]` 与原因。
3. **图片输入用 Base64 或 Data URL**：`decode_qr` 仅支持 PNG/JPEG；`images_to_pdf` 仅支持 JPG/PNG；`read_exif` 支持多种格式但未发现 EXIF 时返回 `found:false`（不是错误）。
4. **JWT 验签密钥只走参数**：不要把真实生产密钥写进对话、文件或日志；`verify_jwt` 只返回校验结果与原因，不回显密钥。`decode_jwt` 仅解析不验签，不能据此信任令牌。
5. **密码安全**：`generate_password` 使用安全随机数，但不要把生成结果长期留在聊天记录或提交进仓库；`check_password_strength` 不返回原密码。
6. **错误处理**：参数缺失、格式非法、超限等返回 `isError:true` + `[INVALID_PARAM] 原因`，修正参数后再试，不要原样重试；未知工具同样返回 `[INVALID_PARAM]`。
7. **与托管版 free-api 视听工坊的区别**：TTS/ASR/OCR/配音/视频转写仍用 `free-api-media` 连接器（涉及令牌与额度）；本技能 22 个工具完全本地，无网络、无计费，两者可同时启用。

## 开发与自测

```bash
cd local_tools_mcp
npm install
npm run verify   # 静态检查 + 14 组单测 + stdio/HTTP/Skill 真 MCP 冒烟
```

结果写入 `local_tools_mcp/verify-results/latest.json`（已忽略，不入库）。
