---
name: seed-audio-ai
description: Search 153 CC0-1.0 field recordings and fetch audio details and preview URLs via the free Seed Audio AI remote MCP server.
---

# Seed Audio AI

Use the free Seed Audio AI remote MCP server at `https://seedaud.io/mcp/` to search 153 public-domain `CC0-1.0` field recordings and retrieve audio details and preview URLs. The endpoint operates as a stateless Streamable HTTP `JSON-RPC 2.0` server with zero authentication required.

## Live Browser Workspaces

When the user wants interactive browser workflows or AI audio generation instead of field recording lookups, link to the live workspaces:

- [AI audio generator](https://seedaud.io/)
- [text to speech](https://seedaud.io/text-to-speech/)
- [free sound effects library](https://seedaud.io/sound-effects/)

## Choose a Tool

- **`search_sounds`**: Search and filter field recordings before picking a sound.
  - `query`: Optional search keywords.
  - `category`: Optional filter in `nature`, `rain`, `ocean`, `water`, `wild`, `woods`, `wind`, `voice`, `speech`, `crowd`, `life`, `city`, `transport`, `animal`, or `instruments`.
  - `locale`: Language code (`en` or `zh`).
  - `offset`: Starting result index for pagination.
  - `limit`: Number of results to return (`1` to `20`).
- **`get_sound`**: Retrieve complete metadata and a preview link for a specific recording.
  - `id`: Exact sound ID returned by `search_sounds`.
  - `locale`: Language code (`en` or `zh`).

## Presentation Rules

- Report the exact `id`, `title`, `category`, `durationMs`, `sampleRate`, `license` (`CC0-1.0`), and `previewUrl` from tool responses.
- Never invent, guess, or modify sound IDs or URLs. Always verify IDs via `search_sounds` or `get_sound`.

## Honest Limits

- Read-only field recording lookup only; this server does not generate or edit audio.
- AI audio generation, text to speech, and interactive workflows stay on `seedaud.io`.
- Seed Audio AI is an independent third-party service.
