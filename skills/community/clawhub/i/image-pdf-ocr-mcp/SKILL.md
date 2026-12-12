---
name: image-pdf-ocr-mcp
description: "MCP server for Image and PDF OCR: text from images and scanned PDF pages, one row per page. Use when you want an AI agent to call the Image Pdf Ocr MCP server (ocr_images_and_pdfs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Image Pdf Ocr MCP"
  source: "https://github.com/mambalabsdev/mcp-image-pdf-ocr"
  npm: "@mambalabsdev/mcp-image-pdf-ocr"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Image Pdf Ocr MCP

## What this does

Takes image or PDF web addresses and returns one row per image or page with the OCR text, word and line counts, and Tesseract's mean confidence. PDF pages with a text layer are read from it.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-image-pdf-ocr": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-image-pdf-ocr"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `ocr_images_and_pdfs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `urls` | array | no | Web addresses of PNG, JPEG, GIF, WebP, BMP, or TIFF images, or PDF files, up to 30 MB each. The address must answer without a login. In Clay, put the column in a one item list. |
| `language` | string | no | Language of the text: eng (default), deu, fra, spa, nld, ita, or por. One language per run; run files in another language as a separate run. |
| `page_layout` | string | no | auto (default) finds columns and blocks, which suits letters, articles, and scans. block reads the page as one block of text. sparse finds scattered text, which suits receipts, forms, signs, and screenshots. |
| `max_pages_per_file` | number | no | Pages to read per PDF, from page 1, up to 100. Default 10. This caps the charge per file. |
| `use_pdf_text_layer` | boolean | no | yes (default): a PDF page that already holds text is read from that text, charged as page-text, which is cheaper and exact. no: every page is read by OCR and charged as page-ocr. |
| `max_files` | number | no | Files to read in this run, up to 1,000. Default 100. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Read the text from this scanned letter PDF."
- "OCR these receipt photos and tell me which ones read poorly."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `page-ocr`, one image or scanned page read by OCR | $0.02 | $0.019 | $0.018 | $0.017 |
| `page-text`, one PDF page read from its text layer | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Failed downloads, unsupported files, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-image-pdf-ocr
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-image-pdf-ocr
- Publisher: Mamba Labs (mambalabsdev)
