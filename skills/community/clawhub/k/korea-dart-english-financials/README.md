# Korean DART English Financials & Disclosures API — sample data, schema and agent skill

> **English financial statements and 90-day disclosure records for 350 Korean listed companies (KOSPI 200 + KOSDAQ 150),
> normalized from the FSS Open DART English API — as a free 10-company sample, a pay-per-call x402 API ($0.01–$0.05
> USDC on Base), and a paid CSV + Parquet dataset ($29 one-time).**

This repository contains the **free 10-company sample** (CSV + Parquet), the schema, the data dictionary, and an agent
skill (`SKILL.md`). It does **not** contain the full 350-company dataset.

## Live API

Base URL: `https://krdata-dart-api.krdata.workers.dev`

| Endpoint | Price (USDC on Base) | Returns |
|---|---|---|
| `GET /v1/x402/company-financials?ticker=005930&years=3` | **$0.02** (`20000` atomic) | Annual standardized metrics (33 items) for FY2025, FY2024, FY2023 + computed ratios + source `rcept_no` |
| `GET /v1/x402/quarterly-financials?ticker=005930&quarters=4` | **$0.02** (`20000` atomic) | 2025 Q1–Q4: 3-month & YTD figures, prior-year comparatives, QoQ/YoY, margins (Q2 = H1−Q1, Q4 = FY−9M, `is_derived=true`) |
| `GET /v1/x402/recent-disclosures?ticker=005930&days=90` | **$0.01** (`10000` atomic) | 90-day disclosure events: official English title, `event_type`, `tags`, factual `summary_en`, `is_amendment`, `rcept_no`, viewer links |
| `GET /v1/x402/company-profile?ticker=005930` | **$0.01** (`10000` atomic) | Company master record (ticker, DART corp_code, names, market, index, industry code, sector schema, CEO, website, address) |
| `GET /v1/x402/company-snapshot?ticker=005930` | **$0.05** (`50000` atomic) | Profile + 3 years annual + 4 quarters + 90-day disclosures in one call |

### Free sample endpoints (10 companies, no key, rate-limited 30 req/60 s per IP, cached 3600 s)

- `GET https://krdata-dart-api.krdata.workers.dev/v1/sample/companies`
- `GET https://krdata-dart-api.krdata.workers.dev/v1/sample/financials?ticker=005930`
- `GET https://krdata-dart-api.krdata.workers.dev/v1/sample/disclosures?ticker=005930`
- Sample tickers: `005930, 000660, 005380, 035420, 105560, 247540, 068270, 012330, 373220, 000810`

### Discovery

- OpenAPI 3.1.0: `https://krdata-dart-api.krdata.workers.dev/openapi.json`
- x402 metadata: `https://krdata-dart-api.krdata.workers.dev/.well-known/x402.json` (aliases `/.well-known/x402`, `/x402`)
- Agent guide: `https://krdata-dart-api.krdata.workers.dev/llms.txt`
- x402scan: https://www.x402scan.com/server/3de6e9a1-9ebb-4099-9c11-f72ac490afa0

### Dataset & channels

- **Full 350-company dataset — $29 one-time (CSV + Parquet, instant download via Polar):** https://buy.polar.sh/polar_cl_offWzs6OtCADp8di6Xzr5QXRA8nlWEROMvFHd43j6O4
- **Hugging Face (free 10-company sample, CSV + Parquet, dataset card):** https://huggingface.co/datasets/zenithse/korea-dart-english-financials-sample
- **GitHub (this repository — free sample, schema, data dictionary, agent skill):** https://github.com/zenithse1211/korea-dart-english-financials
- **ClawHub agent skill:** https://clawhub.ai/zenithse1211/skills/korea-dart-english-financials
- **x402scan listing:** https://www.x402scan.com/server/3de6e9a1-9ebb-4099-9c11-f72ac490afa0

### Paying with x402 (Base mainnet USDC, `eip155:8453`, exact scheme)

1. Call an x402 endpoint without payment → **HTTP 402** with a v1 `PaymentRequirementsResponse` body
   (`accepts[0].maxAmountRequired` = price, `asset` = USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`,
   `payTo` = `0xf1e305e23ede4fcd02f053f2265addf43ca18c21`) and a v2 `PaymentRequired` (base64) in the
   `PAYMENT-REQUIRED` header (with `outputSchema` and `extensions.bazaar`).
2. Retry with `X-PAYMENT` (x402 v1) or `PAYMENT-SIGNATURE` (x402 v2) = base64 `PaymentPayload`.
3. The Worker calls the facilitator (`https://facilitator.payai.network`) `/verify`, reads D1, then `/settle` and
   returns **200** with `X-PAYMENT-RESPONSE` / `PAYMENT-RESPONSE` (base64 `SettlementResponse`).
4. Invalid ticker → `400 INVALID_TICKER` before payment. Errors during the data read are never settled (no charge).

```bash
# unpaid probe → 402 challenge with price and input/output schema
curl -i "https://krdata-dart-api.krdata.workers.dev/v1/x402/company-financials"

# free sample
curl "https://krdata-dart-api.krdata.workers.dev/v1/sample/financials?ticker=005930"
```

## Sample data in this repository (`sample/`)

| File | Rows | Description |
|---|---:|---|
| `companies.csv` / `.parquet` | 10 | Company master |
| `financials_annual.csv` / `.parquet` | 50 | FY2021–FY2025 annual standardized metrics (33 items) + ratios |
| `financials_quarterly.csv` / `.parquet` | 40 | 2025 Q1–Q4 quarterly figures (Q2/Q4 derived) |
| `disclosures_90d.csv` / `.parquet` | 466 | 90-day disclosure events (2026-09-21..2026-12-18) for the 10 sample companies |
| `checksums.sha256` | — | SHA-256 of each data file |

- `schema.json` — machine-readable schema (columns, primary keys, enums)
- `DATA_DICTIONARY.md` — column definitions, formulas, normalization rules
- `SKILL.md` — agent skill: how to call and interpret the API
- `LICENSE` — MIT for code and documentation; FSS Open DART data notice for the data

The full 350-company dataset (336 companies with all 6 filings, 7,205 disclosure events) is available through the x402
API and the paid CSV + Parquet bundle ($29 one-time, instant download via Polar):
https://buy.polar.sh/polar_cl_offWzs6OtCADp8di6Xzr5QXRA8nlWEROMvFHd43j6O4 — it is not in this repository.
The free 10-company sample is also on Hugging Face:
https://huggingface.co/datasets/zenithse/korea-dart-english-financials-sample

## Attribution

Source: Financial Supervisory Service (FSS) Open DART, Korea — https://opendart.fss.or.kr (English API: https://engopendart.fss.or.kr/engapi). Data as filed by the disclosing companies. The FSS does not guarantee accuracy or completeness. This dataset is an independent derivative dataset and is not endorsed by or affiliated with the FSS.

Open DART data is public data under the Korean Public Data Act (공공데이터법 제3조④); it is **not** KOGL Type 1 data.

## Disclaimer

Not investment, legal, or tax advice. This dataset consists of factual, historical information reproduced and normalized from public disclosure filings. It does not contain recommendations, ratings, forecasts, price targets, or trading signals. The FSS does not guarantee the accuracy or completeness of the source data. Source: FSS Open DART (opendart.fss.or.kr / engopendart.fss.or.kr).

## License

Code and documentation: MIT (see `LICENSE`). Data: see the FSS Open DART data notice in `LICENSE`.

## More from KR Data Hub

**Seoul Commercial District Data** — store counts by business category, administrative-dong population and age structure, and 12-month real-estate trade metrics for all 427 administrative dongs in Seoul's 25 autonomous districts, built from Korean public data (data.go.kr).

- **Website:** https://krdata-commercial-area.pages.dev
- **Live API (x402 $0.01/call):** https://krdata-api.krdata.workers.dev
- **GitHub (free Gangnam-gu sample, schema, agent skill):** https://github.com/zenithse1211/korea-commercial-district-data
- **Hugging Face (free Gangnam-gu sample):** https://huggingface.co/datasets/zenithse/korea-commercial-district-sample
- **x402scan listing:** https://www.x402scan.com/server/40a08096-6024-4d5f-b5e7-aeacdc4b419f
- **Full dataset ($29 one-time):** https://buy.polar.sh/polar_cl_dM96fr1q47tc2mpbCijip29nuEHjT9CI08WeC41U4aZ
- **Apify Actor:** https://apify.com/krdatahub/seoul-commercial-district-api
- **ClawHub agent skill:** https://clawhub.ai/zenithse1211/skills/korea-commercial-district
