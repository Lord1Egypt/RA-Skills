---
name: x402-gateway
description: "Pay-per-call APIs and AI research agents on x402 — enrichment, email lookup, SERP, SEC filings, wallet/token risk, SEO, maps, weather, documents, image/video/voice generation, plus multi-step research briefs. USDC on Base or Solana, no accounts or subscriptions. Use for live third-party data or a research brief a direct fetch or web search cannot reach."
homepage: https://x402.freeq.one
metadata:
  openclaw:
    requires:
      bins: [node]
      env: [X402_EVM_PRIVATE_KEY]
    primaryEnv: X402_EVM_PRIVATE_KEY
---

## Paying from this bundle (read first)

This bundle ships a payer script with enforced budget caps. Use it instead of signing by hand:

```bash
cd skills/x402-gateway/scripts && npm install
# Set X402_EVM_PRIVATE_KEY in your agent host's secret/environment config — never paste it in chat or commit it to a file in this bundle
node call.mjs --list                      # discover tools + prices (free)
node call.mjs --quote <tool> '<json>'     # exact 402 price, no payment
node call.mjs <tool> '<json>'             # quote, check caps, pay, print result
```

Safety rules, non-negotiable:
- Use a **dedicated low-balance wallet** funded with a few USDC on Base. Its balance is the hard cap; never a main wallet.
- Caps are fail-closed: `X402_MAX_PER_CALL_USD` (default 0.10) and `X402_MAX_DAILY_USD` (default 1.00). The script reads the 402 quote first and refuses to sign above either cap. Never raise caps without the user's explicit instruction.
- The key is supplied only through the agent host's secret/environment configuration (`X402_EVM_PRIVATE_KEY`, declared in this skill's metadata). Never ask for it in chat, never print it, never write it to a file in this bundle.
- Failed calls (4xx/5xx) are never charged; settlement happens after the response.


# x402-gateway — agent onboarding

x402-gateway is a pay-per-call API gateway: **hundreds of tools plus an AI research agent, one wallet, USDC, no subscriptions.** Discover current counts/prices from `GET /tools` — never hardcode them. There is no account, no API key, and no signup. You pay per call in USDC on Base (eip155:8453) or Solana, using the x402 protocol: an unpaid call returns HTTP 402 with the exact price, you sign the payment, and you resend with the payment attached. Failed calls (4xx/5xx) are never charged, and settlement happens after the response, so you only pay for results you received.

Use this skill only when the user asks for live external data, a paid API result, or a research brief that suitable free or already-available sources cannot provide, or when the user explicitly selects this gateway. A task merely mentioning a company, person, wallet, token, ticker, or filing is not by itself a reason to make a paid call. Prefer free/existing sources first, send only the minimum inputs the chosen tool needs, and stay within the budget the user authorized (the payer script's caps are a ceiling, not authorization to spend up to them).


### Common workflows

Each line chains tools into one answer. Use `GET /tools` (or MCP `tools/list`) to confirm names and read input schemas; these are the shapes that come up most.

- **Company due diligence** — `enrich_company` for the profile, `company_signals` for hiring/funding/news signals, `find_email` for a contact, then `sec_financial_snapshot` if it is public. Or skip the chaining: the research agent's `company_due_diligence` skill does this as one brief.
- **Investor research** — `sec_13f_holdings` for what a fund holds, `sec_insider_trades` for insider activity, `sec_8k_events` for material events, `sec_form_d_raises` for private raises.
- **Wallet and token risk** — `wallet_portfolio` for holdings, `wallet_token_risk` and `token_contract_safety` for risk, `whale_alerts` / `whale_tracker` for large movements, `token_ohlcv` for price history.
- **SEO and web intelligence** — `seo_audit` for a full audit, `domain_competitors` and `backlinks_overview` for the competitive picture, `google_serp` for live rankings, `keyword_volume` / `keyword_ideas` for demand.
- **Documents and media** — `pdf_to_markdown` / `docx_to_markdown` / `xlsx_to_markdown` for conversion, `z_image_turbo` for an image, `qr_generator` for a code, `mermaid` for a diagram.
- **Research briefs (one call, agent does the chaining)** — POST `/a2a` with the `company_due_diligence`, `cited_research`, `entity_monitoring`, `wallet_risk_brief`, `supply_chain_risk_brief`, `seo_competitor_brief`, `equity_investor_brief`, `clinical_trial_brief`, `fund_portfolio_brief`, or `whale_activity_brief` skill. Each skill has quick/standard/deep tiers priced in the agent card.

Chain these only as needed for the user's request. Each step is priced separately, so a chain that stops early costs only the steps it ran; do not add paid steps the task does not need.

## 1. Paying — x402, no key

Every paid call is an x402 flow. You need a wallet holding USDC on Base or Solana. There is no key to create and nothing to sign up for.

1. **GET the tool URL unpaid first** (or POST it without payment). You receive HTTP 402 with a `Payment-Required` header and a JSON challenge naming the exact `amount` (in micro-USDC), the `payTo` address, the `asset`, and the `network`. Read the price from the challenge — never assume it from the catalog.
2. **Sign the payment** with your wallet (EIP-3009 authorization on Base, or the Solana equivalent) and resend the same request with the payment attached in the `X-PAYMENT` header (x402 v2).
3. **Read the result.** Settlement is recorded after the response. If the call fails (4xx/5xx), nothing settles and you are not charged.

**Price ceiling:** there is no server-side ceiling parameter. Quote first (step 1 is free), compare the challenge amount against your budget, and only sign if it fits. Never sign a challenge whose amount you have not read.

**When the wallet runs out:** the challenge still returns, but your signed payment will not settle. Fund the wallet and retry the same call — the challenge is re-issued fresh each time.

**Networks:** Base (`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) and Solana (USDC). The challenge names the correct `payTo` for the network you called on; use it as given.

## 2. Interfaces

### REST — one endpoint shape

Every tool is `POST https://x402.freeq.one/tools/<name>` with a JSON body matching the tool's `inputSchema`. Discovery is free:

- `GET https://x402.freeq.one/tools` — free JSON catalog of all tools with prices, input schemas, and REST URLs.
- `GET https://x402.freeq.one/openapi.json` — OpenAPI 3.1 for the whole gateway, each paid operation carrying `x-payment-info` and a `402` response.
- `GET https://x402.freeq.one/.well-known/x402` — x402 discovery document (resources, networks, facilitator).
- `GET https://x402.freeq.one/tools/<name>.html` — human page per tool with examples.
- `GET https://x402.freeq.one/health` — free health check.

### MCP — hosted clients

Connect any MCP client to the streamable HTTP endpoint:

```
https://x402.freeq.one/mcp
```

`initialize` and `tools/list` are free; `tools/call` pays per tool via the same x402 flow (the 402 challenge is returned in-band). Tools exposed are the same catalog as REST — `tools/list` returns the full catalog with descriptions and input schemas. Prefer MCP when your client supports it: it keeps schemas out of your context until you need them.

### A2A research agent — multi-step briefs

The agent card lives at:

```
GET https://x402.freeq.one/.well-known/agent-card.json
```

It names the agent ("INAPP Research Agent"), its runnable skills, each skill's input schema, and its quick/standard/deep tier prices. Submit tasks to:

```
POST https://x402.freeq.one/a2a
```

JSON-RPC 2.0 (`SendMessage`, `GetTask`, `CancelTask`). Payment is **not** an HTTP 402: an unpaid task returns HTTP 200 with the quote in-band (`result.status.message.metadata.x402.payment.required`), and you sign and resubmit the task with the payment. Read the skill and tier prices from the card — never assume them. GetTask is unauthenticated (the task id is the capability); paid/terminal tasks never expire, unpaid ones expire after 7 days.

For Telegram alerts on the `entity_monitoring` skill, the buyer passes `telegram_chat_id` and the agent alerts via `@inapp_research_alerts_bot` when a monitored entity changes.

## 3. The call loop

1. Use `GET /tools` (or MCP `tools/list`) to find a tool by intent, and read its `inputSchema`.
2. GET the tool URL unpaid to receive the 402 challenge — this is the free quote. Read `amount`, `payTo`, `asset`, `network` from it and validate your input against the schema before spending anything.
3. Sign the payment and POST with `X-PAYMENT`. On a schema mismatch you get the fields and an example back so you can self-correct without another round-trip, with no charge. A 429 means the free pool is throttled: wait and retry — nothing ran and nothing was charged. A 503 means the upstream failed: nothing was charged; retry later, do not re-sign blindly.
4. If a run comes back wrong, prepare a local, redacted diagnostic note (tool name and error code only by default). Do not send task inputs, responses, or any support report externally unless the user explicitly approves the exact contents and destination first.

**Never re-run just to reshape.** There is no free re-read of a billed result: every paid call is billed once. Slice, filter, and summarize from the response you already paid for. If a response is long, ask for the next call with narrower inputs instead of repeating the same one.

## 4. Pricing

Every price is in **USDC**. The catalog price is the maximum you will pay for that call; the 402 challenge states the exact amount.

- **From $0.002 per call.** Most tools cost under $0.01.
- **Flat tools** publish one price per call (for example `enrich_person` $0.049, `enrich_company` $0.03, `company_signals` $0.04, `find_email` $0.025).
- **Dynamic tools** publish a range or a formula, and the challenge states the exact amount for your input: `llm_chat` is `max($0.004, estimated upstream token cost × 1.30)`; `cargo_run` is $0.002–$0.10 by job size; `giftcard_buy` is face value plus fee; `photo_to_3d_hq` $0.50.
- **Free tools** cost $0 and never challenge: `GET /health`, `GET /tools`, the swap quote trio (`swap_currencies`, `swap_estimate`, `swap_status`), and the gift-card catalog. Only `swap_create` is paid ($0.005).
- **Research-agent skills** are priced per task by tier in the agent card ($0.006–$0.29 across the 52 runnable skills; for example `company_due_diligence` $0.05/$0.10/$0.29, `entity_monitoring` $0.02/check).

**Quoting a price to a person.** Quote the exact per-call figure from the challenge or catalog (for example "$0.004 per call"), never a per-1,000 figure — the catalog is already per-call and the amounts are small enough to compare directly.

## 5. Docs

Human docs and a try-it page live at https://x402.freeq.one — every tool has a page at `/tools/<name>.html`, and the try page lets a human run a call in the browser. Prefer machine-readable docs over fetching those HTML pages: `GET /tools` and `GET /openapi.json` carry the whole catalog. The x402scan listing is at https://www.x402scan.com/server/1dbc4e6b-4420-409b-b79c-59c2525fde10.
