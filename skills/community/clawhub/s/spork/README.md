# Spork Plugin, Skill & Remote MCP Bundle

One hosted MCP server and agent skill giving AI coding assistants and chat agents 8 everyday web and media tools behind one credit wallet (`$0.005` per standard call, 100 free trial credits on signup, no card required, 0 credits charged on failures):

- **Website Screenshot** (`screenshot_website`) — desktop, mobile, full-page, element selector, ad/banner blocking
- **URL & Document to Markdown** (`url_to_markdown`) — JS-rendered webpages plus PDF/DOCX/XLSX/CSV
- **URL to Structured JSON** (`url_to_json`) — schema-validated extraction from live webpages
- **HTML / URL to PDF** (`html_to_pdf`) — print-ready PDFs with headers, footers, margins, and CSS
- **Background Removal** (`remove_background`) — crisp BiRefNet cutouts with optional crop or solid/image backdrop
- **Image Transform & Upscale** (`image_transform`) — resize, crop, convert (AVIF/WebP/PNG/JPEG), watermark, ESRGAN upscale
- **Audio Transcription** (`transcribe_audio`) — zero-retention Whisper Large v3 Turbo with SRT/VTT/word timestamps
- **FLUX.2 Image Generation** (`generate_image`) — fast `klein-4b`, HD `klein-9b`, Pro `dev`, reference edits, transparent PNG

Remote MCP Endpoint (Streamable HTTP, OAuth 2.1 + PKCE + Dynamic Client Registration, or Bearer API Key):

```text
https://mcp.spork.run/mcp
```

No-account sandbox (10 free credits/week): `https://mcp.spork.run/try`

## Quick Install

### Skills (`skills.sh` — Claude Code, Codex, Antigravity, Cursor, OpenClaw, Hermes)

```bash
npx skills add spork-run/spork-plugin
```

### Gemini CLI Extension

```bash
gemini extensions install https://github.com/spork-run/spork-plugin
```

### Claude Code / Claude Directory

Add the remote MCP server directly:

```bash
claude mcp add --transport http spork https://mcp.spork.run/mcp
```

The `claude-plugin/` folder in this repository contains the paired Anthropic Directory Plugin Bundle (pointing to the non-generative `https://mcp.spork.run/mcp/core` endpoint).

### Cline

See [`llms-install.md`](./llms-install.md) for autonomous one-click setup in Cline.

### Generic MCP JSON (`mcpServers`)

```json
{
  "mcpServers": {
    "spork": {
      "type": "http",
      "url": "https://mcp.spork.run/mcp"
    }
  }
}
```

## Links

- Website: https://spork.run
- MCP Documentation: https://spork.run/docs/mcp
- Agent Setup Guides: https://spork.run/agents
- Official MCP Registry: `run.spork/mcp`
- Official SDKs (TS/JS, Python, Go, PHP, Ruby, Rust, CLI): https://github.com/spork-run
- Privacy Policy: https://spork.run/legal/privacy
- Terms of Service: https://spork.run/legal/terms
