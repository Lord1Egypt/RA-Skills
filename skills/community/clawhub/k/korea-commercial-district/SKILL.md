---
name: korea-commercial-district
description: Query Seoul commercial-district statistics with the Commercial Area Summary API — store counts by business category, administrative-dong population and age groups, and 12-month apartment/commercial real-estate trade metrics around a point and radius. Use when a user asks about shops, business mix, local population, or property-market context for a location in Seoul, or when an agent needs grounded Korean commercial-area figures instead of guessing.
version: 0.1.0
license: MIT (skill document); data derived from Korean public data — KOGL Type 1, attribution required (see Attribution)
homepage: https://krdata-commercial-area.pages.dev/
repository: https://github.com/zenithse1211/korea-commercial-district-data
---

# Korea Commercial District (상권 요약 API)

Call one public JSON endpoint to get a grounded statistical summary of a Seoul location:
stores within a radius (10 major categories + top 5 subcategories), administrative-dong
population and age structure, and district-level 12-month real-estate trade metrics
(apartment & commercial/office).

Source data: Korean Public Data Portal (data.go.kr) — SEMAS store information (2026-09-30),
MOIS resident registration population (2026-11), MOLIT real-estate trades (2025-12~2026-11).
Derived statistics; not sponsored or endorsed by the data providers. **Statistics only —
not investment, legal, tax, or business advice.**

## When to use

- "How many shops are around Gangnam Station, and what kinds?" → `area-summary` at the station, radius 500.
- "What is the population / age mix of the dong near this address?" → `area-summary`.
- "What do apartment / commercial property trades look like in that district?" → `real_estate_12m` in the response.
- "Compare two nearby spots" → call twice with each point (same radius) and compare fields yourself.

Do **not** use it for locations outside Seoul — beyond 500 m of any covered store the API returns `404 OUT_OF_COVERAGE`.
Do **not** use it to look up individual businesses, contacts, or personal data (the API has none).

## Endpoint

```
GET {API_BASE}/v1/x402/area-summary?lat={lat}&lng={lng}&radius={radius}
```

- `API_BASE`: `https://krdata-api.krdata.workers.dev` (production host, Cloudflare Workers + D1). Website: `https://krdata-commercial-area.pages.dev`.
- The endpoint is paid: **$0.01 USDC on Base per call**, pay-per-call via x402.
- An unpaid request returns **HTTP 402** with the x402 PaymentRequirements: JSON body (v1) `accepts[0]` = `{scheme: "exact", network: "base",
  maxAmountRequired: "10000", asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
  payTo: "0xf1e305e23ede4fcd02f053f2265addf43ca18c21", ...}`, plus a `PAYMENT-REQUIRED` header
  (base64 x402 v2: `network: "eip155:8453"`, `amount: "10000"`).
  **On HTTP 402: stop, tell the user the price ($0.01 USDC on Base) and ask before paying.
  Never pay automatically.** To pay, resend with the base64 PaymentPayload in `X-PAYMENT`
  (x402 v1) or `PAYMENT-SIGNATURE` (x402 v2); a settled call returns `200 OK` with the
  JSON and `X-PAYMENT-RESPONSE` / `PAYMENT-RESPONSE` header. Verification/settlement failure → 402.
- x402 discovery metadata: `GET {API_BASE}/.well-known/x402.json` (also `/.well-known/x402`, `/x402`).
- OpenAPI 3.1.0 discovery spec: `GET {API_BASE}/openapi.json` → the paid route `GET /v1/x402/area-summary` with `x-payment-info` $0.01 fixed USD and x402 protocol details. This is the document x402 directories (x402scan) read to discover the API and its price.
- Live x402scan listing: https://www.x402scan.com/server/40a08096-6024-4d5f-b5e7-aeacdc4b419f
- `GET {API_BASE}/health` → liveness; `GET {API_BASE}/` → self-describing index.

### Parameters

| Name | Required | Type | Description |
|---|---|---|---|
| `lat` | yes | number | WGS84 latitude, −90 to 90 |
| `lng` | yes | number | WGS84 longitude, −180 to 180 |
| `radius` | no | number | metres, default **500**, allowed **100–2000** (alias `radius_m`). Prefer 300 / 500 / 1000. |

### Example request

```bash
# Unpaid request → HTTP 402 + x402 PaymentRequirements ($0.01 USDC on Base)
curl -i "https://krdata-api.krdata.workers.dev/v1/x402/area-summary?lat=37.4979&lng=127.0276&radius=500"
```

Verified reference points (good for smoke tests):

| Place | lat | lng | 500 m stores | Dong | 1st category |
|---|---|---|---|---|---|
| Gangnam Station (강남역) | 37.4979 | 127.0276 | 6,639 | 역삼1동 | Science & Technology 2,386 (35.94%) |
| Yeouido (여의도) | 37.5219 | 126.9245 | 2,920 | 여의동 | Science & Technology 1,304 (44.66%) |
| Hongdae Entrance (홍대입구) | 37.5572 | 126.9245 | 5,399 | 서교동 | Food & Beverage 1,330 (24.63%) |
| Seongsu (성수) | 37.5445 | 127.0557 | 3,186 | 성수2가3동 | Science & Technology 1,211 (38.01%) |
| Myeongdong (명동) | 37.5636 | 126.9826 | 4,711 | 명동 | Retail 1,900 (40.33%) |

## Response (200 OK) — what each field means

```
query                { lat, lng, radius_m }
area                 { sigungu_cd, sigungu_kr, sigungu_en, adong_cd, adong_kr, adong_en,
                       adong_basis, real_estate_unit }
stores               { total_count,
                       by_category: [10 × { code, name_en, name_kr, count, ratio }],
                       top_subcategories: [≤5 × { code, name_en, name_kr, major_code,
                                                   major_name_en, count, ratio }] }
demographics         { reference_month, total_population,
                       age_groups: [4 × { age_group, count, ratio }] }
real_estate_12m      { period, unit, apartment_trade: { count, median_price_manwon },
                       commercial_trade: { count, median_price_manwon }, note }
metadata             { api_version, data_reference_dates, sources[], notes[] }
```

How to read it:

- **`stores.total_count`** — number of stores within `radius` by Haversine distance (R = 6,371,008.8 m).
  This is a count of registered establishments, not foot traffic.
- **`stores.by_category`** — the fixed 10 major categories, sorted by count descending; zero counts are
  still returned. `ratio` is a 0–1 share of `total_count`. Always report code + `name_kr`/`name_en`.
- **`stores.top_subcategories`** — top 5 mid-level categories inside the radius.
- **`area.adong_basis`** — how the administrative dong was picked:
  - `dominant_store_dong_in_radius` — dong with the most stores inside the radius (ties → nearest store).
  - `nearest_store_outside_radius` — no store inside the radius; dong of the nearest store within 500 m.
  Say which basis applies if the user cares which dong the demographics describe.
- **`demographics`** — resident-registration population of that administrative dong for 2026-11;
  age groups `0-19`, `20-39`, `40-59`, `60+` (persons; ratio 0–1 of total population).
- **`real_estate_12m`** — **district (sigungu) level**, not dong level. Completed window 2025-12~2026-11;
  cancelled deals (`cdealType='O'`) and non-positive prices excluded; partial month 2026-12 not included.
  Prices are **KRW 10,000 (만원)** — state the unit, e.g. "263,000만원 (약 26.3억 원)" for apartment median.
- **`metadata`** — always cite `data_reference_dates` and the providers in `sources`
  (SEMAS / 소상공인시장진흥공단, MOIS / 행정안전부, MOLIT / 국토교통부).

## Errors

Body: `{"error": {"code": "...", "message": "...", "details"?: {...}}}`

| HTTP | code | Meaning / what to do |
|---|---|---|
| 400 | `MISSING_PARAMETER` | `lat` or `lng` missing — ask the user for the location / geocode it. |
| 400 | `INVALID_PARAMETER` | Not numeric, out of range, or radius outside 100–2000 — fix the input. |
| 404 | `OUT_OF_COVERAGE` | Point is not within 500 m of a covered store. Coverage: **all 25 autonomous districts of Seoul (sigungu codes 11110–11740; 427 administrative dongs)**. Points outside Seoul (e.g. Pangyo, Haeundae) return this. Tell the user this area is outside coverage; do **not** substitute made-up numbers. |
| 404 | `NOT_FOUND` | Wrong path — check `API_BASE` and endpoint spelling. |
| 405 | `METHOD_NOT_ALLOWED` | Use GET (or HEAD). |
| 500 | `INTERNAL_ERROR` | Transient server error — retry once, then report. |
| 402 | `PAYMENT_REQUIRED` | x402 endpoint only: unpaid or invalid payment (body is the x402 PaymentRequirements JSON), or verification/settlement failed. Ask the user before paying; never pay automatically. |

If a network error or non-JSON response occurs, report it plainly and do not fabricate a result.

## Coverage & limits

- Covered: all 25 autonomous districts of Seoul (sigungu codes 11110–11740), 427 administrative dongs, 552,422 stores, 9,267,084 residents (2026-11).
  A location outside Seoul (more than 500 m from any covered store) will 404.
- Store data is a quarterly snapshot (reference date 2026-09-30); demographics monthly (2026-11);
  real-estate monthly, district-level (2025-12~2026-11).
- Radius must be 100–2000 m. For a wider area, run several queries at different centres instead.
- No personal data, no store-level names or contact details are returned.
- Answers must not claim endorsement by SEMAS, MOIS, or MOLIT, and must include the
  attribution line below when presenting figures.

## Attribution (include when presenting results)

> Source: Commercial Area (Store) Information — SEMAS (2026-09-30); Resident Registration Population —
> MOIS (2026-11); Apartment & Commercial/Office Transaction Price — MOLIT (2025-12~2026-11), via the
> Public Data Portal (data.go.kr). Derived statistics; not endorsed by the data providers. Not investment,
> legal, or business advice.

Korean: 출처 — 소상공인시장진흥공단 상가(상권)정보(2026-09-30) · 행정안전부 주민등록 인구(2026-11) ·
국토교통부 실거래가(2025-12~2026-11), 공공데이터포털. 제공기관의 후원·보증을 받지 않는 가공 통계이며
투자·창업 결과를 보장하지 않습니다.

## Pricing

- API (live, x402 paid): `GET /v1/x402/area-summary` — **$0.01 per call**, pay-per-call via x402 (USDC on Base; `payTo` `0xf1e305e23ede4fcd02f053f2265addf43ca18c21`; discovery `/.well-known/x402.json` and OpenAPI 3.1.0 at `https://krdata-api.krdata.workers.dev/openapi.json`).
- x402scan listing (live): https://www.x402scan.com/server/40a08096-6024-4d5f-b5e7-aeacdc4b419f
- Free sample dataset on Hugging Face: https://huggingface.co/datasets/zenithse/korea-commercial-district-sample
- Full dataset ($29 one-time, 427 dongs, CSV + Parquet): https://buy.polar.sh/polar_cl_dM96fr1q47tc2mpbCijip29nuEHjT9CI08WeC41U4aZ
- Free sample response: `https://krdata-commercial-area.pages.dev/samples/area-summary-gangnam-station-500m.json`
- Full machine-readable overview: `https://krdata-commercial-area.pages.dev/llms.txt`
- Repository: https://github.com/zenithse1211/korea-commercial-district-data
- Support: zenithse1211@gmail.com
