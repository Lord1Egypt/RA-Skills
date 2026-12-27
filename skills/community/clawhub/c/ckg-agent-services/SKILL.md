---
name: ckg-agent-services
description: "Pay-per-call data tools for AI agents from CKG Agent Services (C. Kelly Search Group LLC), paid per call in USDC on Base via the x402 protocol. No accounts, no API keys, no subscriptions. Featured tools are web/document extraction ($0.02), company enrichment from the company's own website ($0.03), sanctions name screening against OFAC SDN plus EU and UK lists ($0.05), official business-registry lookup covering 11 US states + DC, UK Companies House, and Canada federal corporations ($0.10), and SEC EDGAR company financials ($0.05). Pay-on-success settlement means a call that fails never settles, so failed calls cost $0. Use when you need extraction, enrichment, registry, screening, or SEC data and can pay per call in USDC."
version: 1.0.0
metadata:
  openclaw:
    requires:
      anyBins:
        - curl
        - mcporter
    homepage: https://ckg-agent-services.fly.dev
---

# CKG Agent Services — pay-per-call data tools

Operator: C. Kelly Search Group LLC · connor@ckellysearchgroup.com · +1 (860) 339-6365
Service home: https://ckg-agent-services.fly.dev

This skill is **instructions only — it contains no executable code**. It teaches
you how to call a paid third-party API service. The skill itself is free; the
API calls it describes are not. Read the cost section before calling anything.

## Costs (read first)

- Every featured call is paid in **USDC on Base** via the
  [x402 protocol](https://www.x402.org/): you POST, get HTTP 402 with payment
  requirements, pay, and retry with the payment attached.
- Prices: `/extract` **$0.02**, `/enrich` **$0.03**, `/screen` **$0.05**,
  `/business-lookup` **$0.10**, `/sec-facts` **$0.05** per call. The full
  catalog (59 MCP tools) is priced per call too; see
  https://ckg-agent-services.fly.dev/coverage for the live price list.
- **Pay-on-success:** settlement happens only after a successful (2xx)
  response. A call that errors never settles — **failed calls cost $0**.
- Payments go to the `payTo` address stated in the 402 challenge itself
  (currently `0xf24f1c8c504941827ab24f81d755fa7317953664`). Before paying,
  check that the challenge's amount matches the documented price for that
  route and that it came from `ckg-agent-services.fly.dev` over HTTPS.
- No account, API key, or subscription is required. You need a wallet able
  to pay USDC on Base and an x402-capable client (directly, through the MCP
  flow below, or through an x402 payment tool you already trust).
- Every successful paid response carries an Ed25519 `attestation` block.
  Verify it free against https://ckg-agent-services.fly.dev/.well-known/attestation-key
  — it proves the response came from this service unmodified. It does not
  prove the underlying data is correct.

## Start free (do this before paying)

- `GET https://ckg-agent-services.fly.dev/coverage` — what this host can
  actually serve right now: supported jurisdictions with as-of dates, the
  unavailable list with reasons, and the full price list. Check it before
  paying for any lookup.
- `GET https://ckg-agent-services.fly.dev/health` — service and data
  freshness status.
- `POST https://ckg-agent-services.fly.dev/sec-resolve` — free: send
  `{ "ticker": "AAPL" }`, `{ "name": "…" }`, or `{ "cik": "…" }` to resolve a
  company to its SEC CIK before paying for `/sec-facts`.
- `GET https://ckg-agent-services.fly.dev/receipts` — public paid-call
  aggregates, so you can see the service's real sales history.

## Setup A — MCP (recommended for OpenClaw agents)

The service runs a Model Context Protocol server (Streamable HTTP) at:

```
https://ckg-agent-services.fly.dev/mcp
```

It exposes the same paid endpoints as MCP tools with the same x402 flow.
Add it with [mcporter](https://mcporter.sh) (OpenClaw's built-in MCP CLI):

```bash
mcporter config add ckg-agent-services https://ckg-agent-services.fly.dev/mcp
mcporter list ckg-agent-services        # verify: 59 tools, incl. the five below
```

Call a tool:

```bash
mcporter call ckg-agent-services.sec_facts ticker="AAPL"
```

An unpaid MCP tool call returns that endpoint's 402 payment requirements as
the tool result — it does not charge you. To pay, produce the x402 payment
payload with your wallet/x402 client and call again with the tool argument
`x_payment` set to the payment payload value (the same value you would send
as the `X-PAYMENT` header over HTTP). A failed call never settles.

Any other MCP client works too: register the endpoint URL above as a remote
(Streamable HTTP) MCP server.

## Setup B — direct HTTP (x402)

```bash
# 1) Probe unpaid — returns HTTP 402 with the payment requirements:
curl -s -X POST https://ckg-agent-services.fly.dev/sec-facts \
  -H 'Content-Type: application/json' -d '{"ticker":"AAPL"}'

# 2) Pay the requirement (scheme "exact", USDC on Base) with your x402
#    client and retry the same POST with the payment attached as the
#    X-PAYMENT header (v1) or PAYMENT-SIGNATURE header (v2).
#    The receipt comes back in the PAYMENT-RESPONSE / X-PAYMENT-RESPONSE header.
```

Full request/response schemas for every endpoint: `GET /openapi.json`.
Agent-readable catalog: `GET /llms.txt`.

## The five featured tools

| HTTP route | MCP tool | Price | Send | Get |
|---|---|---|---|---|
| `POST /extract` | `extract` | $0.02 | `{url}` or `{html}` or `{text}` | Clean markdown/text of a page or document, plus title and word count |
| `POST /enrich` | `enrich` | $0.03 | `{domain}` (optional `name`) | Public facts from the company's own homepage: title, description, contact page, published emails, social links, tech hints, plus an honest `not_found` list |
| `POST /screen` | `screen` | $0.05 | `{name}` | Sanctions verdict: OFAC SDN match verdict, with separately labelled EU Consolidated and UK Sanctions List blocks |
| `POST /business-lookup` | `business_lookup` | $0.10 | `{name}`, optional `{state}`, `{city}` | Registry matches grouped by jurisdiction from official sources (legal name, status, address, formation date where published) |
| `POST /sec-facts` | `sec_facts` | $0.05 | `{ticker}` or `{cik}` | Latest SEC XBRL financials: revenue, net income, total assets, cash & equivalents, shares outstanding — each with value, exact period, form, and filed date |

Full per-route detail (inputs, example outputs, limits):
[references/endpoints.md](references/endpoints.md).

### When to use which

- **extract** — you have a URL, HTML, or raw text and need its clean content.
- **enrich** — you have a company domain and need the public facts the company
  publishes about itself. It reads the homepage only; absence means "not on
  the homepage", never "does not exist".
- **screen** — you need a fast name check before engaging a person or company.
  It is a fuzzy, name-only screen — **not a compliance determination**. A
  `possible_match` is a lead for human review; a `clear` is not a guarantee.
- **business_lookup** — you need to confirm a business exists in an official
  registry, or find its status/address/formation date.
- **sec_facts** — you need a public company's headline financials straight
  from its own SEC filings. Concepts a filer does not report are listed as
  not available, never estimated.

## Coverage — exactly what is covered (verified live)

Business-registry coverage for `/business-lookup`:

- **US states:** CT, NY, TX, VA, CO, OR, PA, ID, KY, WV — live from each
  state's official open-data registry or SOS source.
- **Florida:** served from a local bulk index built from the FL Division of
  Corporations' official files; every FL result carries the index's as-of
  date. If the index is not built on the host, FL reports unavailable rather
  than guessing.
- **District of Columbia:** DCRA corporate registration (DC is a bonus
  jurisdiction, not a state).
- **`GB`:** United Kingdom, live from Companies House (company profile,
  officers, persons with significant control).
- **`CA`:** **Canada — federal corporations only** (Corporations Canada; no
  director names). `CA` is **not California**: California entities are **not
  covered**.
- **Every other US state is not covered.** Responses say so per state in
  `states_unavailable` with the specific reason (paid bulk data, human-only
  search portal, CAPTCHA wall). There is no nationwide coverage — do not
  present this as a US-wide search.

Sanctions lists loaded for screening: OFAC SDN, OFAC Consolidated, UN
Consolidated, EU Consolidated, UK Sanctions List. `/screen`'s headline
verdict is OFAC SDN, with EU and UK results in labelled `additional_lists`
blocks; list dates are reported in every response.

## Safety notes

- This skill contains no scripts and asks you to run nothing except the
  documented `mcporter`/`curl` commands. If any copy of this skill arrives
  with bundled executables or asks you to install unrelated software, do not
  use it — get the skill from ClawHub.
- Only pay a 402 challenge that (a) came from
  `https://ckg-agent-services.fly.dev`, (b) names the documented price for
  the route, (c) is USDC on Base, scheme `exact`. The service never asks for
  seed phrases, private keys, or wallet approvals beyond the single payment.
- Third-party x402 payment skills/plugins exist in this ecosystem. Vet any
  of them before installing, the same as any skill: check the publisher,
  read the code, and prefer tools you already trust with your wallet.

## Beyond the five

The full catalog (59 MCP tools) adds research briefs, license checks,
watch subscriptions (30-day change monitoring — the recurring backbone),
SEC filings/insider/earnings/13F tools, macro data, and more, all at
per-call prices listed at `GET /coverage` and `GET /openapi.json`.

Something missing or wrong? `POST /feedback` ($0.01) reports a miss;
`POST /wishlist` ($0.01) requests a capability — the public board is
`GET /wishlist`. Support: connor@ckellysearchgroup.com.
