---
name: structmint-bulk-media-upscaler
version: 1.0.2
description: "Bulk download images and files from URLs/HTML/datasets into WebP/AVIF + SHA-256 deduped ZIP or Cloudflare R2/AWS S3/B2 buckets, plus batch 2x/4x Real-ESRGAN ONNX AI image upscaling preserving RGBA alpha ($0.0018/file download, $0.008/upscale, $5/mo free Apify credit)."
---

# StructMint Bulk Media Downloader & 2x/4x AI Image Upscaler Skill

Use this skill when automating high-volume media pipelines for e-commerce (including Google Merchant Center's `500x500 px` minimum image enforcement), digital asset backups, or dataset enrichment without timeout errors, SSRF risks, duplicate files, or lost PNG transparency.

## Mandatory Consent & Cost Gate

Starting a run executes a Pay-Per-Event Apify Actor billed to the Apify account used for the connection (**`$5/mo` free starter credit** included on all Apify accounts — covers ~2,700 downloaded media files or ~625 AI-upscaled images). Before invoking a paid run:
1. Show the user the target tool, URL count, image format / scale settings, and whether files will be saved only to Apify Key-Value Store or synced externally (`uploadToS3: true` to Cloudflare R2 / AWS S3 / Backblaze B2).
2. Confirm the `maxTotalChargeUsd` cap for Actor event charges. The one-image WebP example and the two-image CSV sample both use a `$0.01` cap. Estimate the cap separately for other batches.
3. Wait for explicit user confirmation before executing `tools/call` or passing S3/R2/B2 credentials.

## Available Tools & Transparent Pricing (Free Tier)

| Tool Name | Purpose | Pricing Breakdown |
|---|---|---|
| `structmint_bulk_media_download` | [`structmint/bulk-file-media-downloader`](https://apify.com/structmint/bulk-file-media-downloader) — Download public files/HTML media assets, convert/resize (`optimizeImages`, `webp`/`avif`), strip EXIF, SHA-256 deduplicate, bundle ZIP, or stream directly to R2/S3/B2 | `$0.0018` / file (`$0` failed/deduped), `+$0.0015` / image optimized, `+$0.0025` / 10 MiB KVS stored (`$0` if streaming straight to S3/R2), `+$0.005` / 10 MiB cloud upload, `$0.00005`/GB start |
| `structmint_ai_image_upscaler_2x_4x` | [`structmint/ai-image-upscaler-2x-4x-batch`](https://apify.com/structmint/ai-image-upscaler-2x-4x-batch) — Batch 2x/4x super-resolution with Real-ESRGAN ONNX (`preserveAlpha: true`, `autoOrient: true`, direct `outputUrl` + optional ZIP) | `$0.008` / image (`$0` failed images), `$0.00005`/GB start |

## MCP Connection

### Apify OAuth

Add the following remote HTTP MCP URL to a client that supports OAuth and sign in to Apify when prompted.

```text
https://mcp.apify.com?tools=fetch-actor-details,call-actor
```

Use `structmint/bulk-file-media-downloader` or `structmint/ai-image-upscaler-2x-4x-batch`. [Try one WebP conversion](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#apify-samples), or [prepare a Shopify catalog](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#shopify-csv).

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

Or pinned stdio CLI (`#mcp-v1.2.0` / commit `fee3f3bee25e9adcf8182fd23495ac1013904580`):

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

## Minimal Example Inputs

### 1. Convert product images to WebP and download the ZIP

For one image, use the [capped WebP example](https://github.com/stqnbapxao-source/structmint-b2b-automation-kit/blob/8f71f242cd65cc13253c289075072c2d91699dfb/skills/structmint-automation/SKILL.md#try-one-image-and-retrieve-the-zip). For a Shopify or supplier CSV, use the [CSV input preparer](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#shopify-csv) and start with **Try the sample CSV**. It prepares two unique images as WebP with a `$0.01` cap. You can [preview the sample ZIP](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#zip-example-output) before starting.

Open **Use this batch with Apify MCP** and copy the generated `call-actor` arguments after reviewing the input and charge limit. Keep the returned run ID. If the client stops waiting, use `get-actor-run` with that ID and read the existing `output.archive` or the `ARCHIVE.zip` record in that run's Key-value store.

On the gateway or pinned stdio, call `structmint_bulk_media_download` using the chosen image URLs and a top-level `maxTotalChargeUsd`. For a WebP ZIP, set `optimizeImages: true`, `imageFormat: "webp"`, `createZipArchive: true`, and `maxFiles` to the chosen image count.

### 2. Batch 2x/4x Product Thumbnail Upscale (`structmint_ai_image_upscaler_2x_4x`)

```json
{
  "urls": ["https://example.com/small-thumb-250x250.png"],
  "scale": 4,
  "preserveAlpha": true,
  "autoOrient": true,
  "outputFormat": "png",
  "createZipArchive": false,
  "maxImages": 25,
  "maxTotalChargeUsd": 0.25
}
```
