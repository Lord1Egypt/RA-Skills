---
name: structmint-audio-whisper-rag
version: 1.0.2
description: "Transcribe long-form MP3/MP4/WAV audio, video, and Podcast RSS feeds with incremental episode deduplication (`onlyNew: true`), generating timestamped SRT/VTT captions, Markdown, and token-bounded RAG chunks without 25 MB Whisper upload failures ($0.0055/min or $0.0025/min BYOK, $5/mo free Apify credit)."
---

# StructMint Audio & Podcast Whisper RAG Skill

Use this skill when transcribing long MP3/MP4/WAV media URLs or monitoring Podcast RSS feeds for transcripts, subtitles (SRT/VTT), Markdown summaries, and vector-ready RAG chunks — without hitting 25 MB single-file upload limits or installing FFmpeg/Whisper locally.

## Mandatory Consent & Cost Gate

Starting a run executes the Pay-Per-Event Apify Actor [`structmint/audio-podcast-transcriber`](https://apify.com/structmint/audio-podcast-transcriber) billed to the Apify account used for the connection (**`$5/mo` free starter credit** included on all Apify accounts). Before invoking a paid run:
1. Show the user the target audio URLs or Podcast RSS feeds, `modelSize` (local INT8 vs BYOK key if supplied), and `maxEpisodesPerFeed`.
2. Confirm the explicit `maxTotalChargeUsd` cap for Actor event charges. Use `$0.05` for the built-in clip below. For your own media, check the duration and pricing first.
3. Wait for explicit user confirmation before executing `tools/call`. Never transmit third-party BYOK keys unless the user explicitly provides them for that run.

## Pricing Breakdown (Free Tier)

- **Local Whisper `tiny` / `base` INT8:** `$0.0055` / started audio minute (`$0.0045` Gold+).
- **Local Whisper `small` INT8 (`audio-minute-hq`):** `$0.02` / started audio minute.
- **BYOK (`groq` / `openai` / `deepgram` with auto >25 MB chunking):** `$0.0025` / started audio minute (`$0.002` Gold+).
- **Opt-in `includeRagChunks: true` (`rag-pack-generated`):** `+$0.01` / transcribed file (SRT/VTT/Markdown files in Key-Value Store remain included at zero extra surcharge).
- **Actor start:** `$0.00005` per started GiB of RAM assigned to the run.
- **Incremental RSS Watch Mode (`watchMode: true`, `onlyNew: true`):** No transcription charge for unchanged episodes. The Actor start event still applies.

## MCP Connection

### Apify OAuth

Add the following remote HTTP MCP URL to a client that supports OAuth and sign in to Apify when prompted.

```text
https://mcp.apify.com?tools=fetch-actor-details,call-actor
```

Use `structmint/audio-podcast-transcriber`. [Try the built-in Whisper sample](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#apify-samples) before configuring a podcast feed or a BYOK provider.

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

## Try the 12-second clip and retrieve the captions

Preview the [sample transcript and captions](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#audio-example-output). After the user approves the run, send the following arguments to Apify's `call-actor` tool. This uses built-in Whisper Base, requests one sample clip and leaves RAG and Watch Mode off.

```json
{
  "actor": "structmint/audio-podcast-transcriber",
  "input": {
    "useSampleClip": true,
    "modelSize": "base",
    "byokProvider": "none",
    "maxDurationMinutes": 1,
    "includeSrt": true,
    "includeVtt": true,
    "includeMarkdown": true,
    "saveFilesToKvs": true,
    "includeRagChunks": false,
    "watchMode": false
  },
  "waitSecs": 0,
  "callOptions": {
    "memory": 1024,
    "maxTotalChargeUsd": 0.05
  }
}
```

Keep the returned run ID. Use `get-actor-run` with that `runId` to read the same run if it is still pending or your client stops waiting. After it succeeds, read its dataset with `get-dataset-items` for the transcript and SRT/VTT captions. Each completed record includes `srt` and `vtt` and, when available, the download links `kvsArtifacts.srtUrl` and `kvsArtifacts.vttUrl`. In Apify Console, open that run's Output or its default Key-value store to retrieve the generated captions. The hosted charge estimate at the Free tier is `$0.00555` for one started minute and one GiB, with a `$0.05` cap on Actor event charges.

With `structmint_transcribe_audio_podcast` on the StructMint gateway or pinned stdio, supply the [same sample MP3](https://raw.githubusercontent.com/stqnbapxao-source/structmint-b2b-automation-kit/8f71f242cd65cc13253c289075072c2d91699dfb/samples/sample-podcast-clip.mp3) in `mediaUrls` instead of `useSampleClip`. Pass `maxDurationMinutes` within `extraInput`. Copy the other fields from `input` to the top level of the tool arguments, alongside `maxTotalChargeUsd`.

## Transcribe your first RSS episode

Provide your feed in `rssFeedUrls` and set `maxEpisodesPerFeed` to `1`. Use the [audio cost estimator](https://stqnbapxao-source.github.io/structmint-b2b-automation-kit/#audio-cost) with the episode's duration to choose the cap and `maxDurationMinutes`. Enable RAG only if you need it. For repeated checks, set `watchMode` and `onlyNew` to `true` and reuse a `watchNamespace` dedicated to that feed. The gateway and pinned stdio use `watchStateKey` for the same setting.
