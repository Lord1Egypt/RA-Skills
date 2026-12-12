---
name: business-pdf-field-extractor-mcp
description: "MCP server for Business PDF Field Extractor. Invoice, purchase order, and contract fields from PDFs, with line items and OCR for scans. No AI. Runs on Apify. Use when you want an AI agent to call the Business Pdf Field Extractor MCP server (extract_business_pdf_fields) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Business Pdf Field Extractor MCP"
  source: "https://github.com/mambalabsdev/mcp-business-pdf-field-extractor"
  npm: "@mambalabsdev/mcp-business-pdf-field-extractor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Business Pdf Field Extractor MCP

## What this does

Give PDF addresses. The actor reads each file's text, or runs OCR on scanned pages, works out whether it is an invoice, a purchase order, or a contract, and returns fixed fields. Invoices and purchase orders return numbers, dates, parties, totals, line items, and a check that the amounts add up. Contracts return parties, dates, term, renewal, notice days, governing law, and which standard clauses appear. It uses labels and column position with no AI, so a value with no known label stays null and is listed as missing.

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
    "mamba-business-pdf-field-extractor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-business-pdf-field-extractor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `extract_business_pdf_fields`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `pdf_urls` | array | no | Web addresses of PDF files, up to 1,000. Each file up to 40 MB. The address must answer without a login. In Clay, put the column in a one item list. |
| `pdf_file` | string | no | Optional. One PDF file from your computer, stored in your Apify account. |
| `document_type` | string | no | auto (default) works it out per file. Set invoice, purchase_order, or contract to read every file as that type. |
| `date_order` | string | no | How to read a date such as 03/04/2025 when both readings are valid. mdy (default) reads March 4, dmy reads 3 April. Unambiguous dates ignore this. |
| `read_scans` | boolean | no | yes (default): a page with no text layer goes through OCR, charged per page. no: those pages are skipped and the row says so. |
| `ocr_language` | string | no | Language of scanned pages: eng (default), deu, fra, spa, nld, ita, or por. |
| `max_pages` | number | no | Pages to read per file, up to 500. Default 50. |
| `max_ocr_pages` | number | no | Scanned pages to read per file, up to 100. Default 10. This caps the OCR charge per file. |
| `max_documents` | number | no | Files to read in this run, up to 1,000. Default 100. |
| `line_item_rows` | boolean | no | yes (default): each line item is also its own free row, which suits CSV and Clay. no: line items stay in the line_items field only. |
| `include_text` | boolean | no | yes: add the document text to the row, up to 200,000 characters. Default no. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Extract the fields from this invoice PDF: <address>"
- "Read these purchase orders and list the line items: <addresses>"
- "What is the renewal and notice wording in this contract PDF: <address>"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `document-row`, one PDF with at least one field read | $0.01 | $0.0095 | $0.009 | $0.0085 |
| `ocr-page`, one scanned page read by OCR, charged when OCR returned text | $0.015 | $0.01425 | $0.0135 | $0.01275 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Line item rows, documents with no fields read, failed downloads, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-business-pdf-field-extractor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-business-pdf-field-extractor
- Publisher: Mamba Labs (mambalabsdev)
