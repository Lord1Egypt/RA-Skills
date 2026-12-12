---
name: structmint-pdf-ocr-tables
version: 1.0.2
description: "Extract clean Markdown, line-item JSON tables, bounding boxes, and edition-to-edition price diffs from scanned invoices, receipts, EXIF-rotated photos, and multi-page digital PDFs via RapidOCR ONNX + deterministic PDF table parsing on Apify ($5/mo free credit, $0 failed files)."
---

# StructMint PDF OCR & Structured Table Diff Skill

Use this skill when an agent needs to turn **scanned PDFs, supplier invoices, thermal receipts, rotated phone photos, or multi-page digital PDF catalogs** into reliable structured JSON/CSV tables, Markdown, or RAG chunks without installing PaddleOCR, Tesseract, Ghostscript, or Java locally.

## Mandatory Consent & Cost Gate

Starting a run executes a Pay-Per-Event Apify Actor billed to the Apify account used for the connection (**`$5/mo` free starter credit** included on all Apify accounts — covers ~2,000 scanned OCR pages or ~800 PDF table-diff runs). Before invoking a paid run:
1. Show the user the selected tool, input PDF/image URLs, and estimated page/document count.
2. Confirm the `maxTotalChargeUsd` cap for Actor event charges. Use `$0.01` for the one-document table check below. Estimate the charge separately for your own documents and OCR pages.
3. Wait for explicit user confirmation before executing `tools/call`.

## Which Tool to Choose

| Need | MCP Tool Name | Apify Actor & Pricing (Free Tier) |
|---|---|---|
| **Scanned PDFs, receipts, rotated photos, mixed digital+scanned docs** | `structmint_pdf_image_ocr_text_extractor` | [`structmint/pdf-image-ocr-text-extractor`](https://apify.com/structmint/pdf-image-ocr-text-extractor) — `$0.0025` / OCR page, `$0.0005` / digital text-layer page, `$0.00005`/GB start (**`$0` failed/SSRF-blocked files**) |
| **Digital supplier price lists / multi-page tables & edition cell diffs** | `structmint_extract_diff_pdf_tables` | [`structmint/pdf-structured-tables-watch`](https://apify.com/structmint/pdf-structured-tables-watch) — `$0.006` / extracted PDF doc, `$0.00005`/GB start |

## Verified Capabilities & Edge-Case Handling

- **Hybrid Fast-Path OCR:** Automatically detects digital text pages (`minTextCharsPerPage`) vs scanned pages and routes only image/scanned pages to PaddleOCR v4 ONNX (`ocrMode: "auto"`).
- **Orientation & Minus-Sign Accuracy:** Supports `autoRotate: true` for upside-down/EXIF-rotated scans and preserves negative financial values (e.g., `-1,250.50`) reliably across standard business fonts.
- **Edition-to-Edition Supplier Price Diffs:** With `watchMode: true`, `onlyChanged: true`, `storeCellValuesForDiff: true`, and `rowKeyColumns`, detects exact changed SKU/unit-price rows across updated supplier PDFs and skips unchanged editions cleanly.

## MCP Connection

### Apify OAuth

Add the following remote HTTP MCP URL to a client that supports OAuth and sign in to Apify when prompted.

```text
https://mcp.apify.com?tools=fetch-actor-details,call-actor
```

Use `structmint/pdf-image-ocr-text-extractor` for scans or `structmint/pdf-structured-tables-watch` for digital tables. [Open the Apify samples and workflow kit](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#apify-samples).

Use `fetch-actor-details` to inspect pricing and input fields. For a run, use `call-actor` with the selected Actor ID in `actor`, the Actor fields in `input`, and the confirmed USD limit in `callOptions.maxTotalChargeUsd`. Keep the same run ID for status and output retrieval. [Apify MCP connection and tool reference](https://docs.apify.com/mcp).

### StructMint gateway or pinned stdio

The StructMint tools below use their own input fields and take `maxTotalChargeUsd` at the top level of the tool arguments. Use the gateway or pinned stdio with an Apify token when you need the existing StructMint tool names.


```json
{
  "mcpServers": {
    "structmint": {
      "type": "http",
      "url": "https://structmint-mcp.denkiz-aurora-web.workers.dev/mcp",
      "headers": {
        "Authorization": "Bearer <APIFY_TOKEN>"
      }
    }
  }
}
```

Or local pinned stdio (`#mcp-v1.2.0` / commit `fee3f3bee25e9adcf8182fd23495ac1013904580`):

```json
{
  "mcpServers": {
    "structmint": {
      "command": "npx",
      "args": ["-y", "github:stqnbapxao-source/structmint-b2b-automation-kit#mcp-v1.2.0"],
      "env": {
        "APIFY_TOKEN": "<APIFY_TOKEN>"
      }
    }
  }
}
```

## Check row order on one digital PDF

Use the same synthetic table on three pages. Page 1 is upright. On pages 2 and 3 the PDF rotates the table by 90° and 270° and writes the cells and words in reverse order. After the user approves the charge cap, send these arguments to Apify's `call-actor` tool.

```json
{
  "actor": "structmint/pdf-structured-tables-watch",
  "input": {
    "pdfUrls": ["https://raw.githubusercontent.com/stqnbapxao-source/structmint-b2b-automation-kit/bfa1453490f08096c74a2688a09ab1c768640026/samples/rotated-table-reordered-text.pdf"],
    "tableStrategy": "auto",
    "watchMode": false,
    "includeRagChunks": false,
    "maxPagesPerPdf": 3
  },
  "waitSecs": 0,
  "callOptions": {
    "memory": 512,
    "maxTotalChargeUsd": 0.01
  }
}
```

For `structmint_extract_diff_pdf_tables` on the gateway or pinned stdio, copy the fields from `input` and put `maxTotalChargeUsd` alongside them at the top level. The Free-tier charge estimate for one extracted document at 512 MB is `$0.00605`.

Use `get-actor-run` with the returned `runId` before considering another launch. After it completes, use `get-dataset-items` and check `tables[].pageNumber`, `headers`, and `rows`. Each page should have codes `001`, `007`, `019` with the matching service and rate in the [expected CSV](https://raw.githubusercontent.com/stqnbapxao-source/structmint-b2b-automation-kit/bfa1453490f08096c74a2688a09ab1c768640026/samples/rotated-table-expected-rows.csv). If no rows appear, read `OUTPUT` in that run's default Key-value store for the document counts, notes, and errors.

## Try a scan or compare editions

- For pages that contain an image of text, open the [three-page OCR sample](https://apify.com/structmint/pdf-image-ocr-text-extractor/examples/scanned-pdf-to-markdown-ocr). Check the Markdown and page results before using a larger document.
- For two text-based editions, use the [sample with matching section and code](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#pdf-section-key-sample). Use a dedicated `watchNamespace` (`watchStateKey` on the gateway) and check `reportDiff.cellChanges` in the later edition. The [cell CSV exporter](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#pdf-cell-export) reads the saved Dataset locally for spreadsheet review.
