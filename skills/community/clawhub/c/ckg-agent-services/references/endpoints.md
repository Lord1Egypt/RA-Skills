# CKG Agent Services — featured endpoint reference

Base URL: `https://ckg-agent-services.fly.dev`
MCP endpoint: `https://ckg-agent-services.fly.dev/mcp`
Payment: x402, USDC on Base, scheme `exact`. Pay-on-success: non-2xx outcomes
never settle. Prices below were verified against the live service's
`/coverage` map and its unpaid 402 challenges.

All five tools are read-only lookups. Over MCP, call any of them without
payment first: the tool result is the endpoint's 402 payment requirements.
Retry with the `x_payment` argument set to your payment payload to get the
paid result.

---

## 1. extract — $0.02 per call

- HTTP: `POST /extract` · MCP tool: `extract`
- Input (exactly one of):
  - `{ "url": "https://…" }` — public http/https URL of a page or document
  - `{ "html": "…" }` — raw HTML source
  - `{ "text": "…" }` — raw plain text
- Output: `{ service, source_url, title, word_count, char_count, format, text }`
  — the document as clean markdown/text plus metadata.
- Example unpaid probe:
  `curl -s -X POST https://ckg-agent-services.fly.dev/extract -H 'Content-Type: application/json' -d '{"url":"https://example.com"}'`

## 2. enrich — $0.03 per call

- HTTP: `POST /enrich` · MCP tool: `enrich`
- Input: `{ "domain": "stripe.com" }` (required; no protocol or path).
  Optional `{ "name": "…" }` — a company name associated with the domain.
- Output: `{ service, domain, queried_name, homepage, found: { site_title,
  meta_description, contact_page, published_emails_on_homepage, social_links,
  tech_hints }, not_found: [...], honesty_note }`
- Limits: derived **only** from the company's own public homepage at call
  time. No paid data sources. Fields not on the homepage are listed in
  `not_found` — that means "not published there", not "does not exist".
  Tech hints are inferences from page source, not confirmations.

## 3. screen — $0.05 per call

- HTTP: `POST /screen` · MCP tool: `screen`
- Input: `{ "name": "…" }` — a person or company name.
- Output: `{ service, query, verdict ("clear" | "possible_match"), best_score,
  matches: [...], list: { source, publisher, list_published_date,
  downloaded_at, entries_loaded }, additional_lists: { EU Consolidated and
  UK Sanctions List blocks, separately labelled }, disclaimer }`
- The headline verdict is against the **OFAC SDN** list (cached locally; the
  list's published date and download date are in every response). The EU and
  UK blocks are additional, separately labelled screens.
- Limits: fuzzy, **name-only** matching. A `clear` result is **not** a
  compliance determination and a `possible_match` is **not** a confirmed hit.
  Both need human review with identifiers (DOB, address, ID numbers) before
  any action. For the three-list verdict (OFAC SDN + OFAC Consolidated + UN
  Consolidated) in one call, the catalog also offers `POST /screen-plus`
  ($0.10).

## 4. business_lookup — $0.10 per call

- HTTP: `POST /business-lookup` · MCP tool: `business_lookup`
  (alias: `POST /ct-business` fixes the state to CT)
- Input: `{ "name": "…" }` (required — full name or fragment).
  Optional `{ "state": "…" }` — one of `CT, NY, TX, VA, CO, OR, PA, DC, ID,
  KY, WV, GB, CA` (omit to search all supported jurisdictions; results are
  grouped by jurisdiction). Optional `{ "city": "…" }` filter.
- Output: matches grouped by jurisdiction, each with the official source
  named (source name + URL), legal name, status, address, formation date,
  and registry account number where the source publishes them — plus a
  `states_unavailable` map giving the specific reason for every jurisdiction
  not covered, and a per-jurisdiction error object when a source is
  unreachable (never a fake empty result).
- Coverage, per jurisdiction:
  - CT — Connecticut Business Registry (data.ct.gov), live
  - NY — Dept. of State Active Corporations (data.ny.gov), live
  - TX — Comptroller Active Franchise Taxpayers (data.texas.gov), live
  - VA — State Corporation Commission (data.virginia.gov), live
  - CO — Secretary of State Business Entities (data.colorado.gov), live;
    status/entity-type codes returned exactly as published
  - OR — Secretary of State Active Businesses (data.oregon.gov), live;
    active businesses only, stated in every OR match
  - PA — Dept. of State Registered Businesses (data.pa.gov), live; the
    dataset publishes no per-entity status, so PA `status` is null with a
    note rather than inferred
  - DC — DCRA Corporate Registration (Open Data DC), live
  - ID — Idaho SOSBiz API, live
  - KY, WV — official SOS sources, live per call
  - FL — local bulk index from the FL Division of Corporations' official
    daily files; the index as-of date is in every FL result
  - GB — UK Companies House, live: company profile, officers, and persons
    with significant control
  - CA — **Canada** federal corporations (Corporations Canada), live;
    federal corporations only, no director names. **Not California** —
    California entities are not covered.
- Zero matches is a legitimate result and is reported as `match_count: 0`.

## 5. sec_facts — $0.05 per call

- HTTP: `POST /sec-facts` · MCP tool: `sec_facts`
- Input (one of): `{ "ticker": "AAPL" }` or `{ "cik": "…" }`.
  Resolve a name or ticker first, free: `POST /sec-resolve`.
- Output: `{ service, ticker, cik, facts: { revenue, net_income,
  total_assets, cash_and_equivalents, shares_outstanding — each with value,
  unit, period_start, period_end, form, filed date, and the XBRL concept
  used }, not_available: [...] }`
- Source: the SEC's XBRL company-facts API — figures come straight from the
  filer's own tagged filings. Concepts a filer does not report are listed in
  `not_available`, never estimated or filled from another source.

---

## Payment flow detail (both setups)

1. Call unpaid → HTTP 402. The response carries both x402 shapes: the v2
   `PaymentRequired` object base64-encoded in the `PAYMENT-REQUIRED` header
   (network `eip155:8453`) and the v1 JSON body (network `base`). Both name
   scheme `exact`, the canonical Base USDC contract, the atomic amount, and
   the `payTo` address.
2. Pay the selected requirement and retry the identical request with the
   payment attached: `PAYMENT-SIGNATURE` header (v2) or `X-PAYMENT` header
   (v1). Over MCP, pass the payload as the tool argument `x_payment`.
3. The service verifies and settles through its facilitator **only after**
   the handler returns 2xx. The settlement receipt returns in the
   `PAYMENT-RESPONSE` (v2) / `X-PAYMENT-RESPONSE` (v1) header.
4. If the handler fails (non-2xx), nothing settles — you pay $0.

## Free endpoints worth knowing

| Endpoint | What |
|---|---|
| `GET /coverage` | Live coverage map + full price list — check before paying |
| `GET /health` | Status, payment mode, list freshness |
| `POST /sec-resolve` | Ticker/name/CIK → CIK + canonical name |
| `GET /receipts` | Public paid-call aggregates (sales history) |
| `GET /openapi.json` | OpenAPI 3.1 spec for every endpoint |
| `GET /llms.txt` | Agent-readable catalog |
| `GET /.well-known/attestation-key` | Ed25519 public key + verification steps |
| `GET /wishlist`, `GET /changelog` | Public demand board; what shipped from requests |
