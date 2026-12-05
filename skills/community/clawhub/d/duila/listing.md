# Listing Copy (marketplace-facing, English)

Use these fields when filling marketplace submission forms. Keep wording as written so all channels stay consistent; change it only together with `SKILL.md`.

## Title

`Duila — Text, Image & Video Generation + Tool APIs` (52 chars)

Alternatives:

- `Duila: One API Key for Models and Tools`
- `Duila AI API Skill`

## Short description (≤ 80 chars)

`One API key for text, image, video and third-party tool APIs.`

## Long description

Duila gives your agent one API key for the models and tools it needs:

- **Text** — OpenAI-compatible chat completions.
- **Image** — OpenAI-compatible image generation and edits.
- **Video** — asynchronous video generation with task polling.
- **Tools** — a catalogue of third-party endpoints for search, scraping, papers, data and media, all on the same key and wallet.

The skill is discovery-first. Before each task the agent fetches the live capability overview, the available models, the current USD price, and the wallet balance, then calls the matching endpoint. Model IDs, capabilities and prices are never hard-coded, so the skill keeps working as the catalogue changes.

Everything is billed per use in USD from a single wallet. The agent can quote a tool call before running it and report the expected cost before expensive image or video jobs.

Requirements: a Duila account, an API key stored as `API_KEY` in the project `.env`, and outbound HTTPS access to `https://duila.ai`.

## Category

`Developer tools` / `AI & Machine Learning` / `Productivity`

## Keywords

`text generation`, `image generation`, `video generation`, `OpenAI compatible`, `API gateway`, `tool calling`, `web search`, `scraping`, `pay as you go`, `USD billing`

## Trigger prompts (example user questions)

- "Generate a product photo of a ceramic mug on a wooden desk."
- "Make a 5-second drone shot over a coastline."
- "Summarize the latest papers on graph neural networks — search first, then compare prices."
- "Which text models are available right now, and what do they cost per million tokens?"
- "Check my remaining balance before starting this batch."

## How it works

1. The agent reads `SKILL.md` and loads the API key from `.env`.
2. It calls `GET /v1/skills`, `GET /v1/skills/models` and `GET /v1/skills/models/{name}/pricing`.
3. It calls `/v1/chat/completions`, `/v1/images/generations`, `/v1/videos` or `/v1/tools/run`.
4. Long-running video and tool calls are polled until `completed` or `failed`.

## Pricing

Pay as you go in USD. Every call is deducted from the user's Duila wallet; image, video and tool calls can be quoted before execution. Do not advertise fixed prices in the listing — link users to the live pricing endpoint instead.

## Prerequisites (must appear in the listing)

- A Duila account.
- An API key created at `https://duila.ai/console/api-keys`.
- The key written as `API_KEY=<key>` in the project-root `.env` file.

## Links

- Homepage: `https://duila.ai`
- Skill source: `https://duila.ai/SKILL.md`
- API key console: `https://duila.ai/console/api-keys`
- Capability overview: `https://duila.ai/v1/skills` (requires a key)

## Assets

- `icon.svg` — square icon, white background, black mark. Rasterize to 512×512 PNG if the market requires PNG.
- Optional screenshots: console API-key page, a chat completion, an image result, a video task in progress. Use real product screenshots only; do not mock data.

## Submission snippet (for awesome-list style repos)

```markdown
- [duila](https://duila.ai) — Agent skill for text, image and video generation plus third-party tool APIs through one USD-billed key. Discovery-first: models, prices and balance are fetched at runtime.
```
