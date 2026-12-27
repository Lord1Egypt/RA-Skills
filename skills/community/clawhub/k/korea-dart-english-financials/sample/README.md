# Korean Listed Company Financial Statements & Disclosure Records — English Dataset (dart-en-v1) — FREE 10-COMPANY SAMPLE

10 sample companies (free sample) from a 350-company dataset (KOSPI 200 + KOSDAQ 150, index membership as of the
2026-12-11 KRX regular rebalance), with English-language financial statement figures and 90 days of tagged disclosure
records, normalized from the Financial Supervisory Service (FSS) **Open DART English API**
(`https://engopendart.fss.or.kr/engapi`).

**This is the free sample only** (10 companies). The full 350-company dataset is not distributed here; it is
available through the paid x402 API and the paid dataset bundle (see Links).

## Files

| File | Rows | Description |
|---|---:|---|
| `companies.csv` / `.parquet` | 10 | Company master: ticker, DART corp_code, English/Korean name, market, index membership, industry code, sector_schema |
| `financials_annual.csv` / `.parquet` | 50 | Annual standardized metrics (33 items) + computed ratios, FY2021–FY2025 (10 companies × 5 fiscal years), with source filing number (rcept_no) |
| `financials_quarterly.csv` / `.parquet` | 40 | 2025 quarterly 3-month and YTD figures, prior-year comparisons, QoQ/YoY, margins (2025Q1–2025Q4; Q2/Q4 derived) |
| `disclosures_90d.csv` / `.parquet` | 466 | 90-day disclosure events (2026-09-21..2026-12-18) with English event tags and short factual summary |
| `schema.json` | — | Machine-readable column names, keys, enums |
| `DATA_DICTIONARY.md` | — | Column definitions, normalization rules, calculation formulas |
| `checksums.sha256` | — | SHA-256 of every data file |

## Sample companies (10)

| Ticker | Company (as filed, English) | Market | Index | Sector schema |
|---|---|---|---|---|
| 005930 | SAMSUNG ELECTRONICS CO,.LTD | KOSPI | KOSPI 200 | non_financial |
| 000660 | SK hynix Inc. | KOSPI | KOSPI 200 | non_financial |
| 005380 | HYUNDAI MOTOR CO | KOSPI | KOSPI 200 | non_financial |
| 035420 | NAVER Corporation | KOSPI | KOSPI 200 | non_financial |
| 105560 | KB Financial Group Inc. | KOSPI | KOSPI 200 | financial |
| 247540 | ECOPRO BM CO.,LTD. | KOSDAQ | KOSDAQ 150 | non_financial |
| 068270 | Celltrion, Inc. | KOSPI | KOSPI 200 | non_financial |
| 012330 | HYUNDAI MOBIS CO.,LTD | KOSPI | KOSPI 200 | non_financial |
| 373220 | LG ENERGY SOLUTION, LTD. | KOSPI | KOSPI 200 | non_financial |
| 000810 | SAMSUNG FIRE & MARINE INSURANCE CO.,LTD | KOSPI | KOSPI 200 | insurance |

## What the full dataset contains (350 companies, not in this sample)

- Companies: **350 / 350** (KOSPI 200 = 200, KOSDAQ 150 = 150).
- Filings fetched per company (6 periods): FY2023, FY2024, FY2025 annual reports + 2025 Q1, H1, Q3 interim reports.
  - 336 / 350 companies (96.0%) have all 6 periods; the remainder are recent listings with fewer filed reports.
  - Consolidated statements (CFS) are used when filed (322 companies); otherwise separate statements (OFS) and `basis=OFS` is recorded (28 companies).
- Standard metrics: revenue populated for 336 / 350 companies (14 financial-sector companies have no IFRS Revenue line and are labeled `sector_schema=financial`; 6 insurers use IFRS 17 `Insurance revenue`); operating income, net income, total assets, total liabilities, total equity and operating cash flow populated for 350 / 350 companies (at least one period each).
- Disclosures: 7,205 events across 350 companies (2026-09-21..2026-12-19), classified into 20 English event types.

## Notes on normalization

- Figures are exact integer KRW as filed (no thousands scaling, no currency conversion); no stock price, market capitalization, or trading data is included (index membership was used only to select the universe).
- FY2022 and FY2021 annual rows are the comparative columns (`frmtrm_amount`, `bfefrmtrm_amount`) of the FY2023 annual report (`is_comparative_column=true`).
- Quarterly Q1/H1/Q3 come from interim reports (3-month `thstrm_amount` + YTD `thstrm_add_amount`); Q2 = H1 − Q1 and Q4 = FY − 9M are derived and labeled `is_derived=true`.
- Ratios are computed from filed figures; null when the denominator is null or zero (never filled with 0). No ratio is a forecast, rating, target price, or recommendation.

## Attribution & license

Source: Financial Supervisory Service (FSS) Open DART, Korea — https://opendart.fss.or.kr (English API: https://engopendart.fss.or.kr/engapi). Data as filed by the disclosing companies. The FSS does not guarantee accuracy or completeness. This dataset is an independent derivative dataset and is not endorsed by or affiliated with the FSS.

Open DART data is public data under the Korean Public Data Act (공공데이터법 제3조④) and is **not** licensed under KOGL
(Korea Open Government License) Type 1. This dataset is an independent derivative work; the FSS does not review,
approve, or endorse it. Cite it as: "Source: Financial Supervisory Service (FSS) Open DART, Korea."

## Disclaimer

Not investment, legal, or tax advice. This dataset consists of factual, historical information reproduced and normalized from public disclosure filings. It does not contain recommendations, ratings, forecasts, price targets, or trading signals. The FSS does not guarantee the accuracy or completeness of the source data. Source: FSS Open DART (opendart.fss.or.kr / engopendart.fss.or.kr).

## Links

- Live API (x402, USDC on Base): https://krdata-dart-api.krdata.workers.dev/v1/x402/company-financials?ticker=005930 ($0.02), /v1/x402/company-snapshot ($0.05), and more
- Free API sample (10 companies): https://krdata-dart-api.krdata.workers.dev/v1/sample/companies · https://krdata-dart-api.krdata.workers.dev/v1/sample/financials?ticker=005930 · https://krdata-dart-api.krdata.workers.dev/v1/sample/disclosures?ticker=005930
- OpenAPI 3.1.0: https://krdata-dart-api.krdata.workers.dev/openapi.json
- x402 discovery: https://krdata-dart-api.krdata.workers.dev/.well-known/x402.json
- x402scan listing: https://www.x402scan.com/server/3de6e9a1-9ebb-4099-9c11-f72ac490afa0
