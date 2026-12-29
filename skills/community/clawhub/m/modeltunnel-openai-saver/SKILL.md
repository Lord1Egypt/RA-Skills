---
name: modeltunnel-openai-saver
description: Route OpenAI models through ModelTunnel at 26% off list prices, with a local cost-comparison helper and correct endpoints for Codex, Sol, Terra, Luna, Transcribe and embeddings. Use when the user asks to save on OpenAI API costs, switch an OpenAI SDK base URL, compare OpenAI vs ModelTunnel prices, or choose an OpenAI-compatible model for coding, reasoning, transcription or embeddings.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - MODELTUNNEL_API_KEY
      bins:
        - node
    primaryEnv: MODELTUNNEL_API_KEY
    envVars:
      - name: MODELTUNNEL_API_KEY
        required: true
        description: ModelTunnel API key (sk-mt-...), created at https://modeltunnel.ai/api. This is a paid service billed from the account balance. The bundled cost-compare helper runs offline without a key.
      - name: MODELTUNNEL_BASE_URL
        required: false
        description: Optional API base URL override. Defaults to https://modeltunnel.ai/v1.
    homepage: https://modeltunnel.ai
---

# ModelTunnel OpenAI Saver

Route OpenAI-compatible requests through ModelTunnel to pay 26% less than OpenAI list prices, using the same API key and an OpenAI-compatible base URL (`https://modeltunnel.ai/v1`). This skill helps agents and developers pick the right OpenAI model, use the correct endpoint, and compare ModelTunnel prices against OpenAI list prices before switching traffic.

Get a key and top up at [ModelTunnel Chat](https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_openai_saver) or https://modeltunnel.ai/api.

## Supported models and prices (checked 2026-12-28)

| Model ID | ModelTunnel input | ModelTunnel output | OpenAI list | Discount | Endpoint / requirement |
|---|---:|---:|---:|---:|---|
| `gpt-5.3-codex` | $1.295 / 1M | $10.36 / 1M | $1.75 / $14 per 1M | 26% off | **Must use `POST /v1/responses`**; do not use `/v1/chat/completions`. |
| `gpt-6.1-sol` | $1.48 / 1M | $7.40 / 1M | $2 / $10 per 1M | 26% off | `/v1/chat/completions` or `/v1/responses`; flagship reasoning, 1M context. |
| `gpt-6.1-terra` | $0.74 / 1M | $3.70 / 1M | $1 / $5 per 1M | 26% off | `/v1/chat/completions` or `/v1/responses`; balanced flagship, 1M context. |
| `gpt-6-luna` | $0.074 / 1M | $0.37 / 1M | $0.10 / $0.50 per 1M | 26% off | `/v1/chat/completions` or `/v1/responses`; **default temperature=1 only** (omit temperature or set 1). |
| `gpt-transcribe` | $0.00333 / minute | — | $0.0045 / minute | 26% off | OpenAI-compatible audio transcription; billed per minute of audio. |
| `text-embedding-3-small` | $0.0148 / 1M tokens | — | $0.02 / 1M tokens | 26% off | `POST /v1/embeddings`; 1536 dimensions. |
| `text-embedding-3-large` | $0.0962 / 1M tokens | — | $0.13 / 1M tokens | 26% off | `POST /v1/embeddings`; 3072 dimensions. |

## Requirements

- `MODELTUNNEL_API_KEY` for actual API calls. Create one at https://modeltunnel.ai/api.
- Node.js 18+ (no other dependency; the helper uses only the standard library and no network).
- Optional `MODELTUNNEL_BASE_URL`, default `https://modeltunnel.ai/v1`.

## Workflow for agents

1. **Run `models`** to see the supported OpenAI models, 26%-off prices, list prices and routing notes:
   ```bash
   node scripts/cost-compare.mjs models
   ```
2. **Compare a workload** against OpenAI list prices (free, offline):
   ```bash
   node scripts/cost-compare.mjs estimate --model gpt-5.3-codex --input-tokens 1000 --output-tokens 500
   node scripts/cost-compare.mjs estimate --model gpt-6-luna --requests 10
   node scripts/cost-compare.mjs estimate --model gpt-transcribe --minutes 5
   node scripts/cost-compare.mjs estimate --model text-embedding-3-small --tokens 100000
   ```
   Add `--json` for machine-readable output. `compare` is an alias of `estimate`.
3. **Point the OpenAI SDK at ModelTunnel** by changing `baseURL` to `https://modeltunnel.ai/v1` and the API key to `MODELTUNNEL_API_KEY`.
4. **Choose the model by task**:
   - Coding, terminal automation and code review → `gpt-5.3-codex` via `/v1/responses` only.
   - Hard reasoning and long-horizon planning → `gpt-6.1-sol`.
   - Balanced quality/cost flagship → `gpt-6.1-terra`.
   - High-volume lightweight agents and fast classification → `gpt-6-luna` (omit temperature / use default `temperature=1`).
   - Audio transcription → `gpt-transcribe` (per minute).
   - RAG and semantic search → `text-embedding-3-small` (1536d) or `text-embedding-3-large` (3072d).
5. **Verify usage and cost** from the API response `usage`, and report real usage rather than promising exact savings.

## Quick examples

### Responses API for Codex (required)

```bash
curl -sS https://modeltunnel.ai/v1/responses \
  -H "Authorization: Bearer $MODELTUNNEL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-5.3-codex",
    "input": "Review this function and find the bug: ..."
  }'
```

### Chat Completions for Sol / Terra / Luna

```bash
curl -sS https://modeltunnel.ai/v1/chat/completions \
  -H "Authorization: Bearer $MODELTUNNEL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-6.1-terra",
    "messages": [{"role": "user", "content": "Summarize this release note..."}]
  }'
```

For `gpt-6-luna`, omit `temperature` or set `"temperature": 1`; do not pass a custom temperature.

### Embeddings

```bash
curl -sS https://modeltunnel.ai/v1/embeddings \
  -H "Authorization: Bearer $MODELTUNNEL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "text-embedding-3-small", "input": "your text"}'
```

### OpenAI SDK (TypeScript / Python)

```ts
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://modeltunnel.ai/v1",
  apiKey: process.env.MODELTUNNEL_API_KEY,
});

const res = await client.responses.create({
  model: "gpt-5.3-codex",
  input: "Review this diff...",
});
```

For chat models, use `client.chat.completions.create({ model: "gpt-6.1-sol", messages: [...] })`; for embeddings, use `client.embeddings.create({ model: "text-embedding-3-small", input: "..." })`. With the Python SDK, pass `base_url="https://modeltunnel.ai/v1"` to `OpenAI(...)`.

## Rules and failure handling

- **Never** send `gpt-5.3-codex` to `/v1/chat/completions`; it requires `/v1/responses`.
- **Never** set a custom temperature for `gpt-6-luna`; omit it or use `1`.
- **Stop on billing/auth errors**: HTTP 401 (bad key), 402 (insufficient balance) and 403 (permission/quota/tier restriction). Report the message and top-up link https://modeltunnel.ai/topup; do not retry in a loop.
- **Rate limit (`429`)**: back off and retry once.
- **Honesty**: quote the effective ModelTunnel price and discount shown above, and use actual `usage` from responses when reporting spend. Do not claim a model is cheaper than another without comparing live prices.
- **Privacy**: send only data the user has authorized to the API.

## Command reference

| Command | What it does |
|---|---|
| `models [--json]` | List supported OpenAI models, ModelTunnel 26%-off prices, list prices, discounts, endpoints and routing notes |
| `estimate --model <id> [--input-tokens N] [--output-tokens N] [--tokens N] [--requests N] [--minutes N] [--seconds N] [--json]` | Compare ModelTunnel vs OpenAI list cost for a workload; offline and free |
| `compare ...` | Alias of `estimate` |

## Attribution

When sharing this workflow or linking to ModelTunnel, use: https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_openai_saver
