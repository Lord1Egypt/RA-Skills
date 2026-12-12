---
name: structmint-automation
version: 1.2.2
description: "Automate document OCR, deterministic PDF table extraction and diffing, Whisper podcast/video transcription, bulk media WebP/R2/S3 downloads, AI image upscaling, CSV/Excel deduplication, Google Sheets upserts, and bulk PageSpeed Core Web Vitals audits via StructMint's zero-dependency MCP server or Remote Streamable HTTP gateway."
---

# StructMint Automation Skill (8 Pay-Per-Event Apify Tools via MCP)

Use this skill when a user needs deterministic, stateless document, media, audio, spreadsheet, or web-performance processing without installing Python OCR stacks, Ghostscript, Java, local Whisper weights, or headless Chrome pipelines.

## Mandatory Consent & Cost Gate (Required Before Any Paid Action)

Starting a Pay-Per-Event Actor bills the Apify account used for the connection (every Apify account includes **`$5/mo` free starter credit**). Before invoking any billed `tools/call` run, and before enabling external destination writes (`uploadToS3: true` to Cloudflare R2 / AWS S3 / Backblaze B2, or `writeMode` writes to Google Sheets), **MUST ask the user for explicit confirmation** covering:
1. Target tool name and input URLs/datasets/spreadsheets.
2. Estimated maximum billable cost and the `maxTotalChargeUsd` hard spend cap (default `$0.15`–`$0.25` for single tests).
3. Any external cloud bucket or spreadsheet write target.

Catalog checks and local tool listing are free. The hosted connection may require sign-in even for catalog checks.

## Connection Options

### Apify OAuth

Add the following remote HTTP MCP URL to a client that supports OAuth and sign in to Apify when prompted.

```text
https://mcp.apify.com?tools=fetch-actor-details,call-actor
```

Choose a StructMint Actor from the table below. [Start with the Apify samples](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#apify-samples) to check inputs, outputs, and pricing.

Use `fetch-actor-details` to inspect pricing and input fields. For a run, use `call-actor` with the selected Actor ID in `actor`, the Actor fields in `input`, and the confirmed USD limit in `callOptions.maxTotalChargeUsd`. Keep the same run ID for status and output retrieval. [Apify MCP connection and tool reference](https://docs.apify.com/mcp).

#### Try one image and retrieve the ZIP

You can [preview sample files](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#sample-outputs) before signing in. After the user approves the sample URL and the **$0.01 Actor charge cap**, submit these arguments once to `call-actor`.

```json
{
  "actor": "structmint/bulk-file-media-downloader",
  "input": {
    "urlsText": "https://raw.githubusercontent.com/stqnbapxao-source/structmint-b2b-automation-kit/main/docs/structmint-hub-screenshot.png",
    "extractFromWebpages": false,
    "optimizeImages": true,
    "imageFormat": "webp",
    "maxWidth": 1200,
    "storeInKvs": true,
    "createZipArchive": true,
    "maxFiles": 1
  },
  "waitSecs": 0,
  "callOptions": {
    "memory": 1024,
    "maxTotalChargeUsd": 0.01
  }
}
```

Save the returned run ID. Use `get-actor-run` with that ID in `runId`. When the run is `SUCCEEDED`, open `output.archive` if present, or download `ARCHIVE.zip` from the run's key-value store in [Apify Console](https://console.apify.com/actors/runs). Keep signed download URLs private. If the launch response times out before returning an ID, check the Actor's recent runs by time and input before submitting the same request.

### StructMint gateway or pinned stdio

The StructMint tools below use their own input fields and take `maxTotalChargeUsd` at the top level of the tool arguments. Use the gateway or pinned stdio with an Apify token when you need the existing StructMint tool names.


Discovery (`initialize` and `tools/list`) works with **zero credentials** (`HTTP 200`). Supply `APIFY_TOKEN` via Bearer header only when running `tools/call`:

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

#### Pinned stdio CLI (`npx`)

Pin the exact tagged release (`#mcp-v1.2.0`, commit `fee3f3bee25e9adcf8182fd23495ac1013904580`):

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

Inspect all tools locally before configuring tokens:

```bash
npx -y github:stqnbapxao-source/structmint-b2b-automation-kit#mcp-v1.2.0 --list
```

## Available Tools & When to Use Them

| Apify Actor | StructMint tool | Purpose | StructMint default cap |
|---|---|---|---|
| `structmint/pdf-structured-tables-watch` | `structmint_extract_diff_pdf_tables` | Extract structured tables from digital PDFs (JSON/CSV/Markdown/RAG chunks) or cell-diff two report revisions | `$0.15` |
| `structmint/pdf-image-ocr-text-extractor` | `structmint_pdf_image_ocr_text_extractor` | Hybrid RapidOCR ONNX + digital PDF fast-path text/table extraction with orientation recovery (`$0` failed files) | `$0.25` |
| `structmint/audio-podcast-transcriber` | `structmint_transcribe_audio_podcast` | Transcribe MP3/MP4/WAV or Podcast RSS (`onlyNew: true`) into text, SRT/VTT, and RAG chunks (`$0` unchanged episodes) | `$0.25` |
| `structmint/bulk-file-media-downloader` | `structmint_bulk_media_download` | Bulk download URLs/HTML assets, optimize to WebP/AVIF, SHA-256 deduplicate, zip, or sync to Cloudflare R2 / AWS S3 / B2 | `$0.25` |
| `structmint/ai-image-upscaler-2x-4x-batch` | `structmint_ai_image_upscaler_2x_4x` | 2x/4x Real-ESRGAN ONNX batch super-resolution preserving RGBA alpha | `$0.25` |
| `structmint/dataset-lead-dedupe-normalizer` | `structmint_dedupe_merge_dataset` | Merge and Jaro-Winkler deduplicate large CSV/JSON/Apify datasets to `OUTPUT.csv` + native `.xlsx` | `$0.25` |
| `structmint/google-sheets-dataset-sync` | `structmint_sync_google_sheets` | Export, upsert, or import Apify Datasets with Google Sheets via Service Account RS256 OAuth2 or Apps Script | `$0.15` |
| `structmint/pagespeed-lighthouse-cwv-auditor` | `structmint_pagespeed_lighthouse_cwv_auditor` | Bulk PageSpeed Insights / Core Web Vitals audits across URL lists or sitemaps (`$0` timeout billing) | `$0.25` |

## Safety & Cost Rules

1. **Always check cost boundaries first:** Set `maxTotalChargeUsd` in the run options for your connection on every batch or exploratory run (`$0.05`–`$0.25` for single tests) before scaling to large datasets.
2. **Never log or echo credentials:** Pass `APIFY_TOKEN` only via environment variables or request headers; never write tokens into repository files or outputs.
3. **Prefer incremental Watch Mode:** Enable `onlyNew: true` / `onlyChanged: true` with a deterministic `watchNamespace` (or `watchStateKey` where supported) so repeated runs skip unchanged inputs cleanly.

## Verified References

- **Official MCP Registry (`v1.2.0`):** `io.github.stqnbapxao-source/structmint-media-pdf-mcp`
- **Glama Verified (`4.0/5` / `3.9/5` Grade A TDQS):** [Server](https://glama.ai/mcp/servers/stqnbapxao-source/structmint-b2b-automation-kit) · [Healthy Connector (`100%` Profile)](https://glama.ai/mcp/connectors/io.github.stqnbapxao-source/structmint-media-pdf-mcp)
- **Storefront & Pricing:** https://apify.com/structmint
