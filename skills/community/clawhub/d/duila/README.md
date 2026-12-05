# Duila — One API Key for Models and Tools

**Duila is an API gateway built for AI agents.** One API key and one USD wallet give your agent text, image and video generation, plus a catalogue of third-party tool APIs — search, scraping, papers, data and media — through a single, OpenAI-compatible surface.

This repository is the official **Duila agent skill** in the portable [Agent Skills](https://agentskills.io) format (`SKILL.md`). Install it once and your agent knows how to discover Duila's live models, prices and tools at runtime — nothing is hard-coded, so the skill keeps working as the catalogue changes.

## What your agent gets

- **Text** — OpenAI-compatible chat completions (`POST /v1/chat/completions`)
- **Image** — OpenAI-compatible image generation and edits (`POST /v1/images/generations`, `/v1/images/edits`)
- **Video** — asynchronous video generation with task polling (`POST /v1/videos`)
- **Tools** — third-party endpoints for web search, scraping, academic papers, data and media, all on the same key and wallet (`/v1/tools/discover` → `/v1/tools/inspect` → `/v1/tools/run`)

## Discovery-first by design

Before each task, the agent fetches the live capability overview (`GET /v1/skills`), the models currently available to your key (`GET /v1/skills/models`), the current USD price (`GET /v1/skills/models/{name}/pricing`) and your wallet balance (`GET /v1/skills/balance`). Tool calls can be quoted before they run, and the agent reports `cost_usd` after each run. No stale model lists, no surprise bills.

## Install

### With the skills CLI

```bash
npx skills add edwardcharles88/duila-skill
```

### Manually (any agent)

1. Download the canonical skill file: **https://duila.ai/SKILL.md**
2. Save it as `duila/SKILL.md` in your client's skills directory:

   | Client | Project level | User level |
   | --- | --- | --- |
   | Cursor | `.cursor/skills/duila/SKILL.md` | `~/.cursor/skills/duila/SKILL.md` |
   | Claude Code | `.claude/skills/duila/SKILL.md` | `~/.claude/skills/duila/SKILL.md` |
   | Codex | `.codex/skills/duila/SKILL.md` | `~/.codex/skills/duila/SKILL.md` |
   | Agent Skills | `.agents/skills/duila/SKILL.md` | — |
   | Windsurf | `.windsurf/skills/duila/SKILL.md` | — |

   Clients without a skills directory can use `SKILL.md` as a project instruction file — the document is client-neutral.
3. Create an API key at **https://duila.ai/console/api-keys** and write it into your project-root `.env`:

   ```dotenv
   API_KEY=<your Duila API key>
   ```

4. Reload the client. The skill is ready.

## Requirements

- A Duila account and API key (see above)
- Outbound HTTPS access to `https://duila.ai`

## Pricing

Pay as you go, in USD. Every model and tool call is deducted per use from your Duila wallet; image, video and tool calls can be quoted before execution. Prices are live — the skill reads them from the API instead of advertising fixed numbers.

## Repository contents

| File | Purpose |
| --- | --- |
| `SKILL.md` | The skill itself (canonical source: https://duila.ai/SKILL.md) |
| `skill.json` | Machine-readable manifest: triggers, entrypoints, install steps |
| `openapi.yaml` | Minimal OpenAPI 3.1 wrapper for plugin/Action import (Coze, Dify, GPT-style app markets) |
| `listing.md` | Marketplace listing copy (title, descriptions, keywords, example prompts) |
| `icon.svg` / `icon.png` | Skill icon (SVG source, 512×512 PNG) |

## Links

- Homepage: https://duila.ai
- Skill source: https://duila.ai/SKILL.md
- API key console: https://duila.ai/console/api-keys
- Capability overview: `GET https://duila.ai/v1/skills` (requires a key)

## License

Proprietary. See `LICENSE`. The Duila API itself is a paid service; this skill is its official client guide.
