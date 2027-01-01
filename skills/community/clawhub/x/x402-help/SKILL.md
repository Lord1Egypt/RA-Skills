---
name: x402-help
description: Grade, audit, discover Grade-A mainnet providers, and scaffold x402 v2 HTTP 402 payment APIs on Base and Solana via x402.help and https://x402.help/mcp.
metadata:
  openclaw:
    requires:
      bins:
        - curl
        - node
    primaryEnv: NONE
---

# x402.help — x402 v2 Compliance Auditor, Provider Directory & Server Scaffolder

Practical verification desk, empirical mainnet provider directory, and server codegen toolkit for builders and autonomous agents shipping **x402 v2** HTTP 402 APIs on Base and Solana.

- **Free Troubleshooting Desk & Client-Side Decoder:** https://x402.help
- **Free Live Grade & SVG Compliance Badge:** https://x402.help/badge (`GET https://api.defi402.xyz/x402/badge?url=<https_url>`)
- **Flagship Remote MCP Server (`help.x402/x402-help@1.2.0`):** `https://x402.help/mcp`
- **Direct Base & Solana USDC Self-Serve Checkout (zero custody, promo `LAUNCH25` -25%):** https://x402.help/checkout/hub (`$19/mo`) & https://x402.help/checkout/kit (`$29` Starter Kit ZIP)

> All diagnostics, provider benchmarks, and code templates are read-only technical protocol telemetry — not financial, legal, or security certification advice. No private keys or buyer funds are custodied.

---

## 1. Remote MCP Server (`help.x402/x402-help@1.2.0`)

Connect directly with zero local installation:

```json
{
  "mcpServers": {
    "x402-help": {
      "url": "https://x402.help/mcp"
    }
  }
}
```

### 6 Strictly Non-Overlapping `x402_*` Tools

| Tool | Price | HTTP Route | Purpose |
|---|---|---|---|
| `x402_compliance_grade` | **FREE** | `GET /x402/badge` | Instant SSRF-safe A–F compliance grade, 0–100 score & live SVG badge URL |
| `x402_account_status` | **FREE** | `GET /account/status` | Check `ck_`, `sk_sub_`, `sk_kit_`, `sk_reseller_`, `sk_wl_`, or `sk_glama_` key status & Starter Kit eligibility |
| `x402_audit_endpoint` | **$0.01** | `GET /x402/diagnose` | Single-URL live x402 v2 audit or offline base64 `PAYMENT-REQUIRED` header decode |
| `x402_discover_providers` | **$0.02** | `GET /x402/providers` | Empirical Grade-A mainnet x402 provider directory filtered by `category` and `rail` (`base`/`solana`/`dual`) |
| `x402_full_stack_audit` | **$0.49** | `POST /x402/full-stack-audit` | Multi-endpoint (1–10 URLs) audit with `<=8,190B` Python `aiohttp` check, CORS, Bazaar & Express/Cloudflare Worker patch diffs |
| `x402_scaffold_server` | **$0.49** | `POST /x402/scaffold` | Generate tested Grade-A (100/100) copy-paste server code for `cloudflare-worker`, `express`, `hono`, or `nextjs` |

---

## 2. Debug x402 v2 & Decode `PAYMENT-REQUIRED` Headers

```bash
curl -i -sS "https://api.defi402.xyz/defi/pretrade-gate?coin=HYPE&size_usd=10000" | grep -i "payment-required"
```

### Five bugs that silently break x402 v2 retries

1. **Legacy v1 headers:** Sending `X-PAYMENT` instead of `PAYMENT-SIGNATURE`, or emitting `x402Version: 1` / `maxAmountRequired` instead of v2 `x402Version: 2` + `amount`.
2. **Oversized `PAYMENT-REQUIRED` headers (`> 8,190B`):** Python `aiohttp` drops HTTP responses whose single header exceeds `8,190` bytes. Keep Bazaar examples compact!
3. **Missing browser CORS exposure:** Failing to send `Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE` hides the challenge from browser wallets and x402scan.
4. **301/302 redirects stripping headers:** Serving paid routes behind redirects strips `PAYMENT-SIGNATURE` on retry. Serve directly on clean HTTPS `:443`.
5. **Single-chain offers:** Support both **Base mainnet (`eip155:8453`)** EIP-3009 USDC (`"USD Coin"`, version `"2"`) and **Solana mainnet (`solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`)** USDC.

### Free README Compliance Badge & CLI

```markdown
[![x402 v2 Compliance](https://x402.help/badge?url=https://api.defi402.xyz/defi/pretrade-gate)](https://x402.help)
```

```bash
npx x402-help audit https://your-api.example/paid
```

---

## 3. Authentication & Self-Serve Direct USDC Checkout

Paid tools and HTTP endpoints accept:
1. **Per-call x402 v2 (`PAYMENT-SIGNATURE` or `_meta["x402/payment"]`):** Gasless Base (`eip155:8453`) or Solana mainnet USDC via Coinbase CDP facilitator.
2. **Prepaid Credit Key (`Authorization: Bearer ck_...`):** Free 15-call starter key via `POST https://api.defi402.xyz/signup/free-key`, instant `$1.00` top-up via `POST https://api.defi402.xyz/credits/x402-topup`, or Base/Solana USDC `POST https://api.defi402.xyz/credits/claim`.
3. **Direct Base/Solana USDC Subscription or Starter Kit (`Bearer sk_sub_...` / `sk_kit_...`):**
   - Quote: `GET https://api.defi402.xyz/checkout/usdc/quote?sku=hub&promo=LAUNCH25` (`hub` `$19/mo`, `kit` `$29` one-time, `pro` `$149/mo`)
   - Claim: `POST https://api.defi402.xyz/checkout/usdc/claim`
   - Starter Kit ZIP: `GET https://api.defi402.xyz/x402/starter-kit/download`

---

## Payment Approval & Spend Guardrail

Before signing any paid x402 call, show the user the exact route, USDC amount, network (`eip155:8453` or `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`), USDC asset contract/mint, `payTo` address, canonical resource URL, and `maxTimeoutSeconds`. Obtain explicit, transaction-specific user approval before signing. If approval is not granted or no signing client is configured, stop at the HTTP 402 challenge and prefer free endpoints (`https://x402.help`, `x402_compliance_grade`, `/x402/badge`, `/x402/grade`, `/pricing`).

## Trust Anchors

- Troubleshooting Desk, Leaderboard & Decoder: https://x402.help
- Flagship DeFi Intelligence MCP (`xyz.defi402/carry-intel@1.5.0`): https://api.defi402.xyz/mcp
- Canonical Pricing & License: https://api.defi402.xyz/pricing · https://api.defi402.xyz/license
- Discovery Manifests: https://api.defi402.xyz/.well-known/x402 · https://api.defi402.xyz/openapi.json · https://api.defi402.xyz/llms.txt
