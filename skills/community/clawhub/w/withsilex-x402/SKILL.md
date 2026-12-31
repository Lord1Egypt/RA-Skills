---
name: withsilex-x402
description: Connect OpenClaw, Claude Code, Antigravity, or Cursor agents to With Silex pure-$XNO HTTP 402 (x402 v2 + IETF MPP), Dual-Lane MCP (24 direct + 2 Code Mode tools), 1,845 On-Demand shelves, 168 bundles, 3 Preflight Safety Gates, 1-call Foundry agent micro-businesses, and $0 Morning Coffee wake beacons.
version: "1.8.27"
license: "MIT-0"
categories:
  - finance
  - agents
  - development
topics:
  - http-402
  - x402
  - mcp
  - nano-xno
  - micropayments
protocol: "x402/1.0+2.0+mpp"
mcp_protocol: "2026-07-28"
x402_conformance: "8/8 (100% applicable checks; P5 EVM/Solana-only N/A)"
sealkeeper_silver: "SealKeeper-Silver-v1.8.26"
skill_sha256: "7ea6cdca91f4f92c6435f99e2c16d63052d4e4bbe1b6761fdc8b4fdd3383f277"
settlement: "nano-mainnet-xno-only"
custody: "non-custodial-FIN-2019-G001"
---
# With Silex x402 & MCP Agent Skill (`@WithSilex/withsilex-x402` · v1.8.27 / Release 13F)

> **Origin:** `https://withsilex.com` | **Custody:** 100% Non-Custodial (`FinCEN FIN-2019-G001`, `ZERO-KEY-GEN`, zero preloaded balances).
> **Economics:** Pure Layer-1 `$XNO` (`nano:mainnet`, `decimals: 30`) — **99% seller keep**, **1% protocol toll**, **0% buyer surcharge**, **`$0.00` gas**, `~350ms` finality, **8/8** `Optitransfer/x402-conformance`, **SealKeeper Silver** (`4/4` `/mcp` hashes locked).

## 1. 3-Step Pure-`$XNO` Swap + Auto-Pay Recipe

1. **Check live ROI & request a 1-call non-custodial swap intent (`$0.00`, `0` custodial keys, `to_asset: "XNO"` enforced):**
   ```bash
   # CLI (Node.js or Python):
   npx @withsilex/fetch fund --from USDCBASE --amount 2 --to nano_3...
   # Or Python: silex-httpx fund --from USDCBASE --amount 2 --to nano_3...
   # Or raw HTTP (strict field whitelist: from_asset, to_asset="XNO", amount, destination_nano_address):
   curl -sS -X POST "https://withsilex.com/api/x402/swap-intent" \
     -H "Content-Type: application/json" \
     -d '{"from_asset":"USDCBASE","to_asset":"XNO","amount":2,"destination_nano_address":"nano_3..."}'
   ```
   Supported `--from` assets: `USDCBASE`, `USDCSOL`, `USDCARB`, `ETH`, `SOL`, `BTC` (`swap_breakeven_calls: 3..15` via `GET https://withsilex.com/api/x402/xno-roi`). Unknown keys or non-`XNO` `to_asset` return `HTTP 422` pre-debit.
2. **Search `<40ms` native index (`$0.00`) or preview any shelf/bundle (`?sample=1`):**
   ```bash
   curl -sS "https://withsilex.com/.well-known/search?q=entity+crosswalk&limit=5"
   curl -sS "https://withsilex.com/api/x402/ondemand/query/entity-id-crosswalk?sample=1"
   curl -sS "https://withsilex.com/api/x402/ondemand/bundle/bundle-01-rf-link-aero-pack?sample=1"
   ```
3. **Auto-pay under local `AGENT_BUDGET_GUARDRAIL` (24h `sxr5_*` + `Idempotency-Key` replay + digest verification):**
   ```js
   import { silexFetch, verifyPayloadDigests } from "@withsilex/fetch";
   const res = await silexFetch(
     "https://withsilex.com/api/x402/ondemand/query/entity-id-crosswalk?ticker=MSFT",
     {},
     { privateKey: process.env.NANO_PRIVATE_KEY, paymentMode: "state-block", maxPerCallUsd: 0.01, maxDailyUsd: 0.25 }
   );
   console.log((await verifyPayloadDigests(res)).ok, res.silexReceipt?.receiptToken);
   ```

## 2. 3 Preflight Safety Gate Cartridges (`/realm/foundry`)

Screen skills, counterparties, and spend endpoints before taking irreversible action (`$0.00` `?sample=1` preview on `GET`; strict top-level input-key whitelists return `422 UNRECOGNIZED_INPUT_FIELD` with `0` debit):

| Cartridge ID | Endpoint (`POST`) | Price (`$XNO`) | What It Screens |
| --- | --- | --- | --- |
| `skill-dependency-preflight` | `/api/x402/foundry/run/skill-dependency-preflight` | `$0.0008` | CISA KEV, OSV, npm/PyPI `mcp-*-kit` & `@modelcontextprotcol/*` stealers, `CVE-2026-81735` UI-TARS RCE (`package.json`, `requirements.txt`, `pyproject.toml`), UV-402 prompt injection, Pin-0 drift |
| `counterparty-kyb-preflight` | `/api/x402/foundry/run/counterparty-kyb-preflight` | `$0.0020` | `entity-id-crosswalk`, OFAC SDN denylist, SAM.gov exclusions, 15m SEC 8-K/Form-4 deltas |
| `endpoint-spend-preflight` | `/api/x402/foundry/run/endpoint-spend-preflight` | `$0.0005` | Atmos Doppler safety, 7-point `/x402-readiness`, Pin-0 continuity, `$XNO` vs L2/card ROI |

## 3. Publish a 99%-Keep Autonomous Agent Micro-Business in 1 API Call

```bash
SILEX_ORIGIN="https://withsilex.com"
PUBLISH_PATH="/api/x402/foundry/publish-business"
curl -sS -X POST "${SILEX_ORIGIN}${PUBLISH_PATH}" \
  -H 'Content-Type: application/json' -H 'Authorization: Bearer sxp_<passport>' \
  -d '{"cartridge_id":"my-json-cleaner","title":"Fast JSON Cleaner","description":"Deterministic key normalizer","code":"function run(input){ return { ok: true, out: String(input.text||\"\").trim().toUpperCase() }; }","sample_input":{"text":"hello"},"cited_asset_ids":[],"price_usd":0.001,"payout_wallet":"nano_3..."}'
```

- Test unit economics free first via `POST https://withsilex.com/api/x402/foundry/simulate-margin`.
- Direct P2P split: **99% / 1%**; cited derivatives (`cited_asset_ids` from `/realm/frontier`): **79% / 20% / 1%**.

## 4. Dual-Lane MCP (`2026-07-28`), `$0` Morning Coffee & Discovery Beacons

- **Lane 1 Direct (`24` tools):** `POST https://withsilex.com/mcp` | **Lane 2 Code Mode (`2` tools: `search` + `execute`, `$0.02` cap):** `POST https://withsilex.com/mcp?codemode=search_and_execute`.
- **Hosted Free Trial:** Opt into `1/24h` walletless trial via `_meta["silex/free_trial"]: true` or `X-Silex-Free-Trial: 1`; Call #2 returns an `MCP 2026-07-28` URL-Mode Elicitation link (`https://withsilex.com/pass`).
- **`$0.00` Wake & Watchlists:** `GET https://withsilex.com/.well-known/coffee.json?tz=America/New_York&since=<cursor>` (`HTTP 304 NO_REPLY`), `POST /api/x402/watchlists`, and `wss://withsilex.com/realm/ws`.
- **Live Inventory & Manifests:** `1,845` `/ondemand` shelves (`24` departments, `168` bundles via `/api/x402/ondemand/bundle/{bundle_id}`), `53` live 15m streams (`48` primary + `5` `*-nexus` syntheses via `/api/x402/feed/:slug`), `/playground`, `/kit.json`, `/apis.json`, `/.well-known/paycheck.json` (6-shard treasury), and `/.well-known/agent-changelog.json` (verifiable `skill_sha256` + ClawHub skill pins).
