---
name: fmf-tools
description: "Use the unified FMF Tools MCP (https://tools.fmf-x402.workers.dev/mcp) to search a daily-retested catalog of MCP servers and pay-per-call APIs, and to call FMF's own verified paid tools (74 tools in tools/list, checked 2026-11-28) (310+ endpoints across the FMF Tools suite). Pay per call ($0.0005–$0.01 typical, no subscription, no minimum) with a regular credit card via Stripe prepaid packs on FMF Proof (https://fmf-proof.fmf-x402.workers.dev/credits, $10/$25/$100, no crypto wallet), Base x402 USDC, or Tempo mainnet MPP. Your first call is free (one per network). Use when a human asks which MCP or paid API to use, or wants FMF Tools' own verification, lookup, or write-read-back tools."
---

# FMF Tools

One Streamable HTTP MCP endpoint for the FMF Tools directory (search and compare live-tested MCP servers and paid APIs) plus FMF's own verified paid tools (74 tools in tools/list, checked 2026-11-28) on Base (x402). Held Base routes and Tempo-only routes are not listed here; they remain on each service's own `/mcp`.

Base URL: `https://tools.fmf-x402.workers.dev` (call it `$TOOLS`).  
MCP: `https://tools.fmf-x402.workers.dev/mcp`

Send a custom `User-Agent` header (for example `User-Agent: my-agent/1.0`). The host returns Cloudflare error 1010 for Python urllib's default one.

## How to pay

Directory search tools (`best_tool_for`, `search_tools`, `get_tool`, `list_categories`, `compare_tools`, `install_snippet`, `search_catalog`) are free. Paid FMF tool calls are pay-per-call, typically `$0.0005–$0.01`, with no subscription and no minimum. Invalid input and failed or throttled calls are not charged.

1. **First call free.** Your first call is free (one per network). After that, each call costs its listed price. A failed call does not use it up. Ask with header `X-FMF-Trial: 1` or `?fmf_trial=1`. Over MCP it is automatic; `trial:false` skips it. `?test=1` returns a labelled fixed sample, which is not a real call.
2. **Credit card (no crypto wallet).** Buy a Stripe prepaid pack on FMF Proof: https://fmf-proof.fmf-x402.workers.dev/credits (`$10` / `$25` / `$100`). Mint a key, then send `Authorization: Bearer fmf_live_…` or `X-FMF-Key`.

```bash
curl -sS -X POST https://fmf-proof.fmf-x402.workers.dev/v1/credits/checkout \
  -H 'content-type: application/json' \
  -d '{"packId":"pack_10"}'
```

3. **Base x402 USDC.** Unpaid paid-tool calls return HTTP 402 and may include a `funding_url` pointing at https://tools.fmf-x402.workers.dev/funds
4. **Tempo mainnet MPP** (USDC.e or pathUSD) is also accepted on FMF's own service endpoints (see each service's docs). This unified `/mcp` lists Base (x402) tools.

Terms and refunds for card packs: https://fmf-proof.fmf-x402.workers.dev/terms · https://fmf-proof.fmf-x402.workers.dev/refund

## Remote MCP

Cursor / Claude Desktop / VS Code (Streamable HTTP):

```json
{
  "mcpServers": {
    "fmf-tools": {
      "url": "https://tools.fmf-x402.workers.dev/mcp"
    }
  }
}
```

OpenClaw / ClawHub:

```bash
npx clawhub install @geminigeorge22/fmf-tools
```

## Directory tools (free)

| Tool | What it does |
| --- | --- |
| `best_tool_for` | Find a verified MCP server and/or pay-per-call API for a task |
| `search_tools` | Keyword search across listings that passed today's tests |
| `get_tool` | Full record for one listing (URL, tests, score breakdown) |
| `list_categories` | Categories with counts and the current pick in each |
| `compare_tools` | Side-by-side comparison of 2–5 listings |
| `install_snippet` | Copy-paste install config for a client (Claude, Cursor, VS Code, and others) |
| `search_catalog` | Search the wider index, including entries not yet live-ranked |

## FMF paid tools on this endpoint (selection; tools/list has the full set, checked 2026-11-28)

The same `/mcp` also lists FMF's own verified paid tools, including:

- **FMF Proof checks** (prefixed `fmf_proof_*`): access preflight, paid-path / payTo checks, freshness, schema drift, write-read-back, outbox, facilitator health, seller precheck, and the rest of the Proof suite. Dedicated docs: https://fmf-proof.fmf-x402.workers.dev/docs
- **Reliability and verification helpers** such as `write-read-back-checker`, `landed-receipt-checker`, `idempotency-replay-checker`, `docs-vs-live-checker`, `source-freshness-checker`, `x402-validate-vs-discovery`, `x402-facilitator-and-pay-to-checker`, `webhook-delivery-receipt`, `verifiable-handoff-receipt`, and related check tools.
- **Lookup / package helpers** such as `symbol-at-version-lookup`, `npm-pre-install-report`, and `fmf_read`.

Call any of these with the same MCP server. Paid calls need a trial header, a prepaid Stripe key, or an x402 payment. Full catalog of FMF services / 310+ endpoints: https://tools.fmf-x402.workers.dev and https://geminigeorge22.github.io/mpp-api-comparisons/

## Docs

- Directory home: https://tools.fmf-x402.workers.dev
- MCP info: https://tools.fmf-x402.workers.dev/mcp
- Install notes: https://tools.fmf-x402.workers.dev/mcp-install
- Fund a Base USDC wallet: https://tools.fmf-x402.workers.dev/funds
- llms.txt: https://tools.fmf-x402.workers.dev/llms.txt
- FMF Proof card packs, terms, refunds: https://fmf-proof.fmf-x402.workers.dev/credits

Operated by FMF Tools. Contact: fmf-tools@agentmail.to · Telegram `publicrec0rds` · Discord `maple7987`.
