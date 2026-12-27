---
name: mpprouter-discover
description: Discover paid API services available via MPP Router (apiserver.mpprouter.dev) that accept Stellar USDC payments. Triggers on prompts like "summarize X using parallel.ai via MPPRouter", "search with exa via mpp", "find a Stellar-paid API for <task>", "list mpp services", "what APIs can I pay for with stellar". Returns matching catalog entries and prices. Discovery alone never authorizes provider calls or payment.
---

# discover-mpprouter

High-level discovery for the MPP Router service catalog. Lets agents find paid APIs on Stellar mainnet without hardcoding URLs. This skill only reads the public catalog. It does not call a provider, does not load a key and does not pay. Calling a service is the separate `pay-per-call` skill.

## What is MPP Router?

[MPP Router](https://www.mpprouter.dev) is a Stellar-native 402 proxy. It takes USDC payments on `stellar:pubnet` and forwards your request to upstream merchant APIs — Parallel.ai, Exa, Firecrawl, OpenRouter, and more. You pay once in Stellar USDC and get back whatever the upstream merchant returns. No need to hold USDC on Base/Tempo.

**Mainnet only.** The router does not run on testnet.

## When to trigger

- "Summarize https://stripe.com/docs using parallel.ai search via MPPRouter"
- "Search for X via exa through mpp"
- "Scrape this page with firecrawl — use stellar to pay"
- "List available MPP services"
- "What paid APIs can I call with stellar USDC?"
- The user explicitly asks to discover an MPP Router service or an API payable with Stellar. A general task or a product name alone does not start a network request.

## Flow

1. **Discover** — `GET https://apiserver.mpprouter.dev/v1/services/catalog` returns the live service list.
2. **Match** — pick the service whose `id` or `category` best fits the user's intent. Ask the user if ambiguous.
3. **Report** — return the matching entries with `id`, `price`, `method`, `public_path`, `payment_mode` and the `docs` links.

Discovery ends here. The catalog request is an unauthenticated `GET` and nothing else is sent.

If the user also asked for the paid call, that is a different skill: read `skills/pay-per-call/SKILL.md` and pass it the entry's `public_path`, `method` and expected amount and recipient. `pay-per-call` owns the request, the 402 challenge and the confirmation before any mainnet payment.

## Service catalog

The catalog is live and large (~500 services). Always call
`/v1/services/catalog` fresh — never hardcode a list, never cache for
more than a minute.

### Payment-mode labels (IMPORTANT for the LLM)

The catalog exposes a `verified_mode` field per service. The discover
skill reads it and tags each record with a `payment_mode` string:

- **`charge`** (`✓ verified charge`) — end-to-end verified to work with
  this skill's Stellar charge flow. Safe to call. Known-good as of
  2026-08-10 (12): `anthropic_chat_completions`, `coingecko_simple_price`,
  `deepgram_deepgram_list-models`, `deepseek_chat`, `exa_search`,
  `firecrawl_scrape`, `grok_grok_chat`, `groq_chat`, `mistral_mistral_chat`,
  `parallel_search`, `perplexity_perplexity_chat`, `storage_upload`
  (plus `tavily_tavily_search`, first paid-verified 2026-08-10).
  Every service on this list was verified with a **real paid call through
  the production Router**. For the live view, read the catalog's
  `charge_rozo_verified` / `charge_rozo_verified_at` fields — newly
  verified services appear there in real time — and the tx-hash audit
  trail of verification payments is published in
  [`rozo-mpprouter/docs/verified-runs.json`](https://github.com/mpprouter/rozo-mpprouter/blob/main/docs/verified-runs.json).
- **`session`** (`⚠ session-only`) — upstream merchant is session-mode
  only. The router now correctly advertises `stellar.intents: ["channel"]`
  (no `charge`) for these services. To use them, the agent must have a
  registered Stellar channel contract — see the `stellar-agent-wallet`
  root SKILL.md "Out of scope" section. Affected:
  `anthropic_messages`, `openai_chat`, `openrouter_chat`, `tempo_rpc`.
  Charge-mode clients cannot call these services.
  (`gemini_generate` is currently `payment_status: unavailable` — the
  upstream merchant's Google API key is invalid; do not offer it.)
- **`unverified`** (`· unverified`) — the router hasn't labeled
  `verified_mode` (or labeled it as the literal string `"false"`, which
  is a router-side catalog-generator bug). ~97% of the catalog is in
  this bucket. Most of these work but we can't prove it without a paid
  probe. Treat as cautiously optimistic: acceptable to call on user
  request, but warn the user that it's not formally verified.

### What to tell the user about each label

Report the label with every match. If the user has asked for the paid
call, the label decides what `pay-per-call` may be handed:

1. Fetch the catalog fresh.
2. Find the best service match.
3. Check its `payment_mode`:
   - `charge` → may be handed to pay-per-call. This is still a real-money
     mainnet payment: pay-per-call's own confirmation gate applies (it
     prompts before every mainnet payment unless the user has set a
     session `--max-auto` ceiling). "Verified" describes the service
     record, not permission to spend without the user seeing it.
   - `session` → **do not call it by default.** Tell the user: "This
     service is currently in session-only mode on MPP Router. Paying via
     Stellar charge mode would succeed but the upstream would reject the
     receipt, so you'd lose the fee with no result. Waiting on a
     router-side fix. Alternative service?" The ONE exception: the user,
     after reading exactly that warning, explicitly says to proceed
     anyway and accepts the fee is likely lost — then hand it to pay-per-call.
     There is no other path to calling a `session` service.
   - `unverified` → may be handed to pay-per-call (through the same
     confirmation gate), with a brief caveat to the user ("this service
     isn't formally verified for Stellar charge mode — let me know if
     the call fails after payment").

## Service record shape

Discover enriches each record with a `payment_mode` field (one of
`charge`, `session`, `unverified`) derived from `verified_mode`. This
is the field the LLM should branch on — it normalizes the router's
raw `verified_mode` string (which can be missing or literally
`"false"`) into a fixed vocabulary.

```json
{
  "id": "exa_search",
  "name": "Exa – Search the web",
  "category": "search",
  "description": "Search the web",
  "public_path": "/v1/services/exa/search",
  "method": "POST",
  "price": "$0.005/request",
  "payment_method": "stellar",
  "network": "stellar-mainnet",
  "asset": "USDC",
  "status": "active",
  "methods": { "stellar": { "intents": ["charge", "channel"] } },
  "docs": {
    "homepage": "https://docs.exa.ai",
    "llms_txt": "https://docs.exa.ai/llms.txt"
  },
  "verified_mode": "charge",
  "payment_mode": "charge"
}
```

### `docs` field — upstream API documentation

The router forwards request bodies as-is without transformation. Clients
must know each upstream API's request format. The `docs` field provides
the upstream's own documentation:

| Sub-field | What it is | Use when a request body is needed |
|---|---|---|
| `llms_txt` | LLM-readable docs (69/88 providers) | The first link to give for the request format. |
| `api_reference` | Full API reference (8/88 providers) | Detailed endpoint docs, for when `llms_txt` is missing or insufficient. |
| `homepage` | Docs homepage (82/88 providers) | Fallback when neither of the above is available. |

Return these links with the match. If `docs.llms_txt` exists it is the
best source for the request format; otherwise `docs.api_reference`,
then `docs.homepage`. If none exists, tell the user the request body
format will have to come from them.

19 providers have no `llms_txt` — these include Google Gemini, Google
Maps, Nansen, Parallel, Allium, AgentMail, and several Tempo-proxied
third-party APIs.

## How to run

```bash
# List all services
./node_modules/.bin/tsx skills/discover/run.ts

# Filter by category
./node_modules/.bin/tsx skills/discover/run.ts --category search

# Match a free-text intent (uses simple keyword match)
./node_modules/.bin/tsx skills/discover/run.ts --query "web search"

# JSON output for piping
./node_modules/.bin/tsx skills/discover/run.ts --json
```

## Output for a later paid call

```bash
# Pick one service and print its record. The `expect` fields carry the
# catalog-advertised amount and recipient, so that pay-per-call can
# refuse a 402 that tries to redirect funds or inflate the price.
./node_modules/.bin/tsx skills/discover/run.ts --query "web search" --pick-one --json
```

This prints `public_path` and `method`. It also prints
`expect.amount_usdc` when the catalog price can be read as a number, and
`expect.pay_to` when the catalog names the recipient; either can be
absent, and an absent field means there is nothing to check the 402
against for that value — say so to the user. The command that uses
these fields is documented in `skills/pay-per-call/SKILL.md`, not here.

## Anti-patterns

- ❌ Don't hardcode service paths — the catalog is the source of truth.
- ❌ Don't treat a discovery request as permission to call or pay — return the matches and stop.
- ❌ Don't pay twice for one call — credentials are single-use and HMAC-bound to amount/currency/recipient.
- ❌ Don't use testnet — MPP Router is mainnet-only.
- ❌ Don't cache the catalog for more than a minute — prices and service availability can change.
