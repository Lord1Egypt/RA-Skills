---
name: ai-cartoon-generator
description: Generate stylized cartoon and anime images or transform photos into cartoons via Toonderly (AI Cartoon Generator) REST API and MCP Server. Use when the user asks to generate a cartoon, anime avatar, Pixar-style illustration, or cartoonize a photo URL and save the output locally.
---

# AI Cartoon Generator (Toonderly) Agent Skill

Generate cartoon and anime images directly from your coding agent using [AI Cartoon Generator (Toonderly)](https://aicartoongenerator.io).

## Prerequisites

1. Create a personal API key (`acg_live_...`) at [https://aicartoongenerator.io/mcp](https://aicartoongenerator.io/mcp) (Settings → API Keys).
2. Export the key in your environment:

```bash
export TOONDERLY_API_KEY="acg_live_YOUR_API_KEY"
```

## Workflow

### 1. Discover available styles (free, no key needed)

```bash
node skills/ai-cartoon-generator/scripts/generate.mjs --list-styles
```

Or call directly:

```bash
curl -s https://aicartoongenerator.io/api/v1/styles
```

### 2. Generate a cartoon image (text-to-image or image-to-image)

```bash
node skills/ai-cartoon-generator/scripts/generate.mjs \
  --style pixar-3d \
  --prompt "A cheerful corgi astronaut floating near Saturn" \
  --aspect-ratio 1:1 \
  --output ./corgi-cartoon.png
```

For photo-to-cartoon (image-to-image), pass a public HTTPS `--image-url`:

```bash
node skills/ai-cartoon-generator/scripts/generate.mjs \
  --style ghibli \
  --image-url "https://example.com/portrait.jpg" \
  --output ./portrait-ghibli.png
```

### 3. Check remaining credits

```bash
curl -s https://aicartoongenerator.io/api/v1/credits \
  -H "Authorization: Bearer $TOONDERLY_API_KEY"
```

## Notes

- Only pass subject and scene details in `--prompt`; style directives are applied automatically by Toonderly's server-side style presets.
- Image generation is asynchronous; the bundled `generate.mjs` script submits the task, polls `/api/v1/tasks/{taskId}` until completion, prints the permanent R2 URLs, and downloads the final image when `--output` is provided.
- For MCP-native clients (Cursor, Claude Desktop, Windsurf), connect directly to `https://aicartoongenerator.io/api/mcp`.
