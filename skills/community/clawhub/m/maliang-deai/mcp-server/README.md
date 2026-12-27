# @maliangwriter/deai-mcp

Standalone Model Context Protocol (MCP) server for **maliang-deai** (v0.2):

- **5 Zero-Key Local Tools** (offline, zero Python required; 5 domain profiles: `fiction`, `article`, `academic`, `marketing`, `tech`; `ZH / EN / JA / KO`):
  - `scan_ai_tics` — score prose (0–100, higher = stronger AI patterns), confidence, line-numbered priority paragraphs
  - `scan_file` — scan a local Markdown/text file directly
  - `scan_workspace` — batch-scan a directory and rank hotspot files
  - `extract_fact_lock` — extract protected Fact-Lock v2 anchors (numbers, prices, citations, LaTeX math, code blocks, inline code, CLI flags, URLs, quotes)
  - `verify_fact_diff` — audit all active Fact-Lock v2 anchors and measure before/after score delta
- **4 Optional Maliang Chinese De-AI API v1 Tools** (`MALIANG_API_KEY`):
  - `deai_account`, `deai_quote`, `deai_rewrite` (with spend guard, `Idempotency-Key`, and automatic Fact-Lock v2 audit), `deai_list_jobs`.

## Configuration

```json
{
  "mcpServers": {
    "maliang-deai": {
      "command": "npx",
      "args": ["-y", "@maliangwriter/deai-mcp"],
      "env": {
        "MALIANG_API_KEY": "ml_sk_optional"
      }
    }
  }
}
```

## Build

```bash
npm install
npm run build
```
