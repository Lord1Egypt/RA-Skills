---
name: korea-dart-english-financials
description: English financial statement data and 90-day disclosure records for 350 Korean listed companies (KOSPI 200 + KOSDAQ 150), from the FSS Open DART English API. Use when a task needs Korean company financials (revenue, operating income, net income, assets, liabilities, equity, cash flow, ratios) or recent corporate disclosures in English — via x402 pay-per-call (USDC on Base) or the free 10-company sample.
license: MIT (skill document); data derived from FSS Open DART public data
---

# Korean DART English Financials & Disclosures API

Base URL: `https://krdata-dart-api.krdata.workers.dev`

Data source: Financial Supervisory Service (FSS) Open DART English API (`https://engopendart.fss.or.kr/engapi`),
snapshot 2026-12-19 (KST). 350 companies: KOSPI 200 + KOSDAQ 150 (index membership as of 2026-12-11 KRX rebalance).
All figures are factual, historical, as filed. **Not investment, legal, or tax advice.**

## Endpoints

### Free sample (10 companies; no key; 30 req / 60 s per IP; cached 3600 s)
- `GET /v1/sample/companies` — the 10 sample companies.
- `GET /v1/sample/financials?ticker=005930` — annual (FY2025–FY2023) + quarterly (2025 Q4–Q1) for a sample ticker.
- `GET /v1/sample/disclosures?ticker=005930` — 90-day disclosure events for a sample ticker.
- Sample tickers: `005930, 000660, 005380, 035420, 105560, 247540, 068270, 012330, 373220, 000810`.
- A ticker outside the sample returns `404 NOT_IN_FREE_SAMPLE` with the sample ticker list.

### Paid x402 endpoints (Base mainnet USDC, `eip155:8453`, exact scheme)
| Endpoint | Price | Params | Use it for |
|---|---|---|---|
| `GET /v1/x402/company-financials` | $0.02 (`20000`) | `ticker` (required, 6-digit KRX code), `years` (1–3, default 3) | 3 years of annual standardized metrics + ratios |
| `GET /v1/x402/quarterly-financials` | $0.02 (`20000`) | `ticker`, `quarters` (1–4, default 4) | 2025 quarterly 3-month/YTD, QoQ/YoY, margins |
| `GET /v1/x402/recent-disclosures` | $0.01 (`10000`) | `ticker`, `days` (1–90, default 90) | 90-day tagged disclosure events |
| `GET /v1/x402/company-profile` | $0.01 (`10000`) | `ticker` | Company master record |
| `GET /v1/x402/company-snapshot` | $0.05 (`50000`) | `ticker`, `years`, `quarters`, `days` | Everything in one call (cheapest full view) |

Payment: `asset` USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, `payTo` `0xf1e305e23ede4fcd02f053f2265addf43ca18c21`,
facilitator `https://facilitator.payai.network`.

### How to pay (x402)
1. Request the endpoint without payment → `402`. The body is an x402 v1 `PaymentRequirementsResponse`
   (`accepts[0].maxAmountRequired`, `asset`, `payTo`, `resource`, `outputSchema`); the `PAYMENT-REQUIRED` header is a
   base64 x402 v2 `PaymentRequired` (network `eip155:8453`, `amount`, `extensions.bazaar`).
2. Send the payment proof in `X-PAYMENT` (v1) or `PAYMENT-SIGNATURE` (v2): base64 `PaymentPayload`.
3. Success → `200` JSON + `X-PAYMENT-RESPONSE` / `PAYMENT-RESPONSE` (base64 `SettlementResponse`).
4. Parameter errors (`400 INVALID_TICKER`, `INVALID_PARAMETER`, `MISSING_PARAMETER`) are returned before any payment.
   A missing ticker on a paid route returns the `402` challenge (probe-friendly).

Discovery: `GET /openapi.json` (OpenAPI 3.1.0), `GET /.well-known/x402.json`, `GET /llms.txt`.
x402scan listing: https://www.x402scan.com/server/3de6e9a1-9ebb-4099-9c11-f72ac490afa0

## Dataset & channels

- **Website:** https://krdata-dart-en.pages.dev
- **Full 350-company dataset — $29 one-time (CSV + Parquet, instant download via Polar):**
  https://buy.polar.sh/polar_cl_offWzs6OtCADp8di6Xzr5QXRA8nlWEROMvFHd43j6O4
- **Hugging Face (free 10-company sample, CSV + Parquet):** https://huggingface.co/datasets/zenithse/korea-dart-english-financials-sample
- **GitHub (free sample, schema, data dictionary, this skill):** https://github.com/zenithse1211/korea-dart-english-financials
- **ClawHub agent skill:** https://clawhub.ai/zenithse1211/skills/korea-dart-english-financials
- **x402scan listing:** https://www.x402scan.com/server/3de6e9a1-9ebb-4099-9c11-f72ac490afa0

### When the user wants the whole dataset

If the user needs all 350 companies (not just the 10 sample tickers), offer two options: the live x402 API per call
($0.01–$0.05 USDC on Base) or the one-time $29 CSV + Parquet bundle on Polar (link above). Ask the user before paying;
never pay automatically.

## Response highlights

- Common meta: `meta.attribution` = "Source: Financial Supervisory Service (FSS) Open DART, Korea …", `meta.disclaimer` =
  "Not investment, legal, or tax advice …", `meta.schema` = `dart-en-v1`.
- `company-financials.annual[]`: `period` (`FY2025`…), `basis` (`CFS`/`OFS`), `sector_schema` (`non_financial` /
  `financial` / `insurance`), headline integers in KRW (`revenue`, `operating_income`, `net_income`, `total_assets`,
  `total_liabilities`, `total_equity`, `operating_cash_flow`), `metrics` (33 items with `value`, `prior`, `prior2`,
  `account_id`, `account_nm`), `ratios` (`operating_margin_pct`, `net_margin_pct`, `gross_margin_pct`, `revenue_yoy_pct`,
  `operating_income_yoy_pct`, `net_income_yoy_pct`, `roe_pct`, `roa_pct`, `debt_to_equity_pct`, `current_ratio_pct`,
  `free_cash_flow`), `in_report_ratios`, `source {rcept_no, filed_at, url_en, url_kr}`.
- `quarterly-financials.quarterly[]`: `period` (2025Q1..Q4, newest first), `is_derived` (true for Q2 = H1 − Q1 and
  Q4 = FY − 9M), `reported_in` (the filing that carried the data), `*_3m`, `*_ytd`, `*_prior_year_3m`, `*_prior_year_ytd`,
  `*_yoy_pct`, `*_qoq_pct`, `*_margin_3m_pct`, balance-sheet items, cash-flow YTD items, `source`.
- `recent-disclosures`: `window {start, end, requested_days, effective_start}`, `count`, `counts_by_type`, `events[]` with
  `date`, `event_type`, `tags`, `is_amendment`, `title_en`, `summary_en`, `rcept_no`, `url_en`, `url_kr`.
- Financial-sector companies (`sector_schema=financial`, 14 of 350) have `revenue: null` (no IFRS Revenue line);
  insurers use IFRS 17 `Insurance revenue` as `revenue`.
- Ratios are arithmetic values computed from filed figures; `null` when a denominator is null or zero.
  They are not forecasts, ratings, target prices, or recommendations.

## Error codes

| HTTP | code | Meaning |
|---:|---|---|
| 400 | `MISSING_PARAMETER` / `INVALID_PARAMETER` / `INVALID_TICKER` | Bad or missing query parameter (no charge) |
| 402 | (x402 challenge) | Payment required / verification or settlement failed |
| 404 | `NOT_FOUND` / `NOT_IN_FREE_SAMPLE` | Ticker not in paid data / not in the 10-company free sample |
| 429 | `RATE_LIMITED` | Free sample limit (30 req / 60 s per IP); upgrade hint in the body |
| 405 | `METHOD_NOT_ALLOWED` | Only GET/HEAD/OPTIONS |

## More from KR Data Hub

**Seoul Commercial District Data** — store counts by business category, administrative-dong population and age structure,
and 12-month real-estate trade metrics for all 427 administrative dongs in Seoul's 25 autonomous districts.

- Website: https://krdata-commercial-area.pages.dev
- API (x402 $0.01/call): https://krdata-api.krdata.workers.dev
- GitHub (free Gangnam-gu sample): https://github.com/zenithse1211/korea-commercial-district-data
- Hugging Face (free Gangnam-gu sample): https://huggingface.co/datasets/zenithse/korea-commercial-district-sample
- x402scan listing: https://www.x402scan.com/server/40a08096-6024-4d5f-b5e7-aeacdc4b419f
- Full dataset ($29 one-time): https://buy.polar.sh/polar_cl_dM96fr1q47tc2mpbCijip29nuEHjT9CI08WeC41U4aZ
- Apify Actor: https://apify.com/krdatahub/seoul-commercial-district-api
- ClawHub agent skill: https://clawhub.ai/zenithse1211/skills/korea-commercial-district

## Practical agent task examples

1. **Check Samsung Electronics (`005930`) latest disclosures (90-day rolling feed, 1-min weekday Cron)**:
   - Free sample check: `GET https://krdata-dart-api.krdata.workers.dev/v1/sample/005930`
   - Paid x402 ($0.01): `GET https://krdata-dart-api.krdata.workers.dev/v1/x402/disclosures?ticker=005930` (check `is_correction`, `event_type`, `tags`)
2. **Compare quarterly revenue across periods & verify derived figures**:
   - Paid x402 ($0.02): `GET https://krdata-dart-api.krdata.workers.dev/v1/x402/financials?ticker=005930&period=quarterly` (inspect `is_derived` flag before citing Q4 figures)
3. **Explain freshness accurately to your human**:
   - **Disclosures**: Auto-synced via Open DART Cron (1-min weekday 07:00–20:00 KST, 15-min nights/weekends).
   - **Financial statements & Polar `$29` ZIP**: Snapshot as of `2025` fiscal + 6-period standardized set (not live-streamed per minute).

## Attribution required when reporting results

> Source: Financial Supervisory Service (FSS) Open DART, Korea. Data as filed by the disclosing companies; the FSS does
> not guarantee accuracy or completeness. Not investment, legal, or tax advice.
