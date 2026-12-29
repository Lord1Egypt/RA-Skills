# Image2PPT Official Agent Skill

**Official hosted cloud skill for [image2ppt.com](https://image2ppt.com) — zero local Python/OCR/ML setup.**

Convert flat slide images, screenshots, AI-generated slides, and PDFs into editable PowerPoint (`.pptx`) files with native text boxes, shapes, and tables via Image2PPT's remote MCP server (`https://image2ppt.com/mcp`) or REST API (`/api/v1`).

> **Supported formats**: MCP/REST API accept **PNG, JPEG, WebP, GIF, and PDF only** (`image-only .pptx` upload is web-only at [image2ppt.com](https://image2ppt.com)).

## Why this official skill (Zero Local Dependencies)

Unlike third-party local conversion scripts (such as local OCR/ML pipelines that require Python environments, heavy model weights, Tesseract/PaddleOCR, or GPU setup), this repository is the **official thin skill for [image2ppt.com](https://image2ppt.com)**:

- **Zero local ML / OCR / Python setup** — conversion runs on Image2PPT's hosted cloud engine.
- **Zero-key OAuth via Remote MCP** — connect `https://image2ppt.com/mcp` with OAuth 2.1; new accounts can try it directly with signup bonus credits.
- **100% plaintext & transparent (MIT)** — no bundled binaries, no obfuscated code, and no hidden remote scripts.

---

## Install

### Agent Skills (`skills.sh` — Claude Code, Cursor, Codex, Antigravity, etc.)

```bash
npx skills add image2ppt/image2ppt-skill
```

### ClawHub (OpenClaw)

```bash
npx clawhub install image2ppt
```

### Remote MCP Server Configuration (`https://image2ppt.com/mcp`)

Add Image2PPT as a Streamable HTTP MCP server (OAuth 2.1 with PKCE — no API key required):

```json
{
  "mcpServers": {
    "image2ppt": {
      "type": "http",
      "url": "https://image2ppt.com/mcp"
    }
  }
}
```

> Official MCP Registry ID: `com.image2ppt/image2ppt`

### REST API Fallback (No MCP)

If your agent runs in a terminal or CI environment without MCP, set `IMAGE2PPT_API_KEY` (created at [image2ppt.com/developer](https://image2ppt.com/developer)) and use the transparent `curl` commands in [SKILL.md](./SKILL.md) or the official SDKs:

- Python: `pip install image2ppt` ([PyPI](https://pypi.org/project/image2ppt/))
- Node.js / TypeScript: `npm install image2ppt` ([npm](https://www.npmjs.com/package/image2ppt))

---

## 中文快速安装

[image2ppt.com](https://image2ppt.com/zh) 官方云端 Skill，**免本地安装 Python / OCR / 机器学习模型**，直接将幻灯片截图、AI 生成图和 PDF 转为带原生可编辑文本框、形状和表格的 `.pptx`（MCP / REST API 仅支持 PNG / JPEG / WebP / GIF / PDF；图片版 `.pptx` 请使用网页端）。

```bash
# skills.sh（Claude Code / Cursor / Codex / Antigravity）
npx skills add image2ppt/image2ppt-skill

# ClawHub（OpenClaw）
npx clawhub install image2ppt
```

或直接在支持 MCP 的客户端配置远程地址：`https://image2ppt.com/mcp`（浏览器 OAuth 登录，新账号可直接使用注册赠送积分，无需配置 API Key）。

## 日本語クイックインストール

[image2ppt.com](https://image2ppt.com/ja) 公式クラウド Skill です。**ローカルへの Python・OCR・ML 環境構築は不要**で、スライド画像や PDF を編集可能な PowerPoint（`.pptx`）に変換します（MCP / REST API は PNG / JPEG / WebP / GIF / PDF 対応、画像のみの `.pptx` は Web 版のみ）。

```bash
# skills.sh（Claude Code / Cursor / Codex / Antigravity）
npx skills add image2ppt/image2ppt-skill

# ClawHub（OpenClaw）
npx clawhub install image2ppt
```

リモート MCP サーバー `https://image2ppt.com/mcp`（OAuth 2.1・API キー不要）を直接設定して利用することもできます。

---

## Security & Official Links

This repository contains only plaintext Markdown instructions (`SKILL.md`, `README.md`) and an MIT `LICENSE`. The conversion engine is a hosted service at [image2ppt.com](https://image2ppt.com).

- Website: [https://image2ppt.com](https://image2ppt.com)
- Remote MCP Endpoint: `https://image2ppt.com/mcp`
- API Documentation: [https://image2ppt.com/docs/api](https://image2ppt.com/docs/api)
- OpenAPI Spec: [https://image2ppt.com/.well-known/openapi.json](https://image2ppt.com/.well-known/openapi.json)
- Official SDK Repo: [https://github.com/image2ppt/image2ppt-sdk](https://github.com/image2ppt/image2ppt-sdk)

## License

[MIT](./LICENSE)
