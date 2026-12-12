---
name: media-url-transcriber-mcp
description: "MCP server for Media URL Transcriber. Transcribe direct audio and video file links on your own speech to text key. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Media URL Transcriber MCP server (transcribe_media_urls) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Media URL Transcriber MCP"
  source: "https://github.com/mambalabsdev/mcp-media-url-transcriber"
  npm: "@mambalabsdev/mcp-media-url-transcriber"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Media URL Transcriber MCP

## What this does

Give direct audio or video file links and your own Deepgram, AssemblyAI, Groq, or OpenAI key. The actor sends each file to that provider and returns one row per file with the transcript, timestamped segments, language, and duration. You pay your provider directly and pay this actor per media minute. It does not download from platforms such as YouTube or TikTok.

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
    "mamba-media-url-transcriber": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-media-url-transcriber"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `transcribe_media_urls`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `media_urls` | array | no | Direct links to audio or video files (mp3, wav, m4a, mp4, and others) that answer without a login. Platform pages such as YouTube, TikTok, Instagram, Vimeo, or Spotify are refused with a free row. In Clay, put the column inside a one item list. |
| `provider` | string | no | Whose API transcribes the file, on your key: deepgram (default), assemblyai, groq, or openai. openai takes files up to 25 MB; the others read the URL. |
| `api_key` | string | no | Your own key for the provider above. It is stored encrypted by Apify, sent only to that provider, and never written to a row or a log. With no key the run checks up to 3 files and transcribes nothing, for free. |
| `model` | string | no | Optional. The provider's model name. Defaults: deepgram nova-3, assemblyai its own default, groq whisper-large-v3-turbo, openai whisper-1 (the only one accepted there). |
| `language` | string | no | Optional. A language code such as en or de. Empty lets deepgram and assemblyai detect it; whisper models detect it on their own. |
| `diarize` | boolean | no | yes or no (default no). Labels who spoke each segment. deepgram and assemblyai only; your provider may bill it as an add on. |
| `include_segments` | boolean | no | yes (default) or no. Adds a list of segments with start and end seconds to each row. |
| `max_charge_usd` | string | no | Optional. No new file starts once this is used up. A transcript your provider already billed is still delivered, charged up to this amount, and the run then stops. It limits this actor's charge, not your provider's bill. |

## Example prompts

- "Transcribe this podcast episode file on my Deepgram key."
- "Turn these 10 recorded call files into text with speaker labels."
- "Check whether these media links can be read before I transcribe them."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `media-minute`, one minute of media transcribed, rounded up per file | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Refused, failed, and silent files, media checks with no key, and refused input are free. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-media-url-transcriber
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-media-url-transcriber
- Publisher: Mamba Labs (mambalabsdev)
