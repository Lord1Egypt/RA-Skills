---
name: youtube-transcript-chapters-rag
description: "Cloud-IP safe YouTube transcript extraction with chapters, SRT/VTT, clickable ?t= keyword jump links, sponsor detection, and overlapping RAG chunks (no YouTube API key)."
version: 1.1.0
---

# YouTube Transcript, Chapters & RAG Chunks Extractor

Powered by **ClearStream** (`clearstream/youtube-transcript-chapters-mcp` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.49/1k videos; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/youtube-transcript-chapters-mcp` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"urls":["https://www.youtube.com/watch?v=jNQXAC9IVRw"],"languages":["en"],"includeMarkdown":true,"includeRagChunks":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/youtube-transcript-chapters-mcp
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/youtube-transcript-chapters-mcp`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Extract the full transcript, chapter breakdown, and RAG chunks for https://www.youtube.com/watch?v=jNQXAC9IVRw.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
