# Data Dictionary — dart-en-v1

Snapshot: 2026-12-19 (KST). Currency: KRW, exact integer amounts as filed (no thousands scaling).

## companies.csv

| Column | Description |
|---|---|
| ticker | KRX 6-character stock code (e.g. 005930) |
| corp_code | DART 8-digit company code (e.g. 00126380) |
| name_en | Official English company name from Open DART `company.json` |
| name_kr | Korean company name from Open DART `company.json` |
| market | KOSPI or KOSDAQ (corp_cls Y/K) |
| index_member | KOSPI 200 or KOSDAQ 150 (2026-12-11 rebalance) |
| industry_code | DART industry code (KSIC-based `induty_code`) |
| sector_schema | non_financial / financial / insurance — determines which statement lines apply |
| fiscal_month | Fiscal year-end month from Open DART `acc_mt` (12 for all 350 companies) |
| ceo_name | CEO name as filed (may contain Korean characters) |
| established_date | Establishment date (YYYYMMDD) from Open DART |
| website | Company website from Open DART |
| address | Registered address as filed |
| reporting_periods_available | Number of the 6 target filings (FY2023, FY2024, FY2025, 2025Q1, 2025H1, 2025Q3) available |
| disclosures_90d | Number of disclosures in the 90-day window |

## financials_annual.csv

One row per company per fiscal year (FY2021–FY2025). FY2023, FY2024, FY2025 come from that year's annual report
(`thstrm_amount`). FY2022 and FY2021 are the comparative columns (`frmtrm_amount`, `bfefrmtrm_amount`) of the
FY2023 annual report (`is_comparative_column=true`). Each row records its source `rcept_no` and `filed_at`.

| Column | Description |
|---|---|
| basis | CFS (consolidated) if filed, else OFS (separate) |
| rcept_no / filed_at | DART receipt number and filing date of the report used |
| period_end | Fiscal year end (YYYY-12-31) |
| revenue | Revenue (KRW) |
| cost_of_sales | Cost of sales (KRW) |
| gross_profit | Gross profit (KRW) |
| sga_expenses | Selling, general and administrative expenses (KRW) |
| operating_income | Operating income (KRW) |
| finance_income | Finance income (KRW) |
| finance_costs | Finance costs (KRW) |
| other_gains | Other gains (KRW) |
| other_losses | Other losses (KRW) |
| profit_before_tax | Profit (loss) before tax (KRW) |
| income_tax_expense | Income tax expense (income) (KRW) |
| net_income | Profit (loss) for the period (KRW) |
| net_income_attributable_to_owners | Profit (loss) attributable to owners of the parent (KRW) |
| basic_eps | Basic earnings (loss) per share (KRW) |
| diluted_eps | Diluted earnings (loss) per share (KRW) |
| total_assets | Total assets (KRW) |
| current_assets | Current assets (KRW) |
| non_current_assets | Non-current assets (KRW) |
| cash_and_cash_equivalents | Cash and cash equivalents (KRW) |
| total_liabilities | Total liabilities (KRW) |
| current_liabilities | Current liabilities (KRW) |
| non_current_liabilities | Non-current liabilities (KRW) |
| total_equity | Total equity (KRW) |
| equity_attributable_to_owners_of_parent | Equity attributable to owners of the parent (KRW) |
| non_controlling_interests | Non-controlling interests (KRW) |
| retained_earnings | Retained earnings (KRW) |
| issued_capital | Issued capital (KRW) |
| operating_cash_flow | Cash flows from operating activities (KRW) |
| investing_cash_flow | Cash flows from investing activities (KRW) |
| financing_cash_flow | Cash flows from financing activities (KRW) |
| capex | Purchase of property, plant and equipment (KRW) |
| dividends_paid | Dividends paid (KRW) |
| (computed) operating_margin_pct = operating_income / revenue * 100 |
| (computed) net_margin_pct = net_income / revenue * 100 |
| (computed) gross_margin_pct = gross_profit / revenue * 100 |
| (computed) revenue_yoy_pct = (revenue - revenue_prior) / |revenue_prior| * 100 |
| (computed) operating_income_yoy_pct, net_income_yoy_pct — same formula |
| (computed) roe_pct = net_income / average(total_equity, total_equity_prior) * 100 |
| (computed) roa_pct = net_income / average(total_assets, total_assets_prior) * 100 |
| (computed) debt_to_equity_pct = total_liabilities / total_equity * 100 |
| (computed) current_ratio_pct = current_assets / current_liabilities * 100 |
| (computed) free_cash_flow = operating_cash_flow - capex |

Ratio rules: computed from filed figures; null when the denominator is null or zero (never filled with 0).
No ratio here is a forecast, rating, target price, or recommendation.

## financials_quarterly.csv

2025Q1..2025Q4. Q1/H1/Q3 come from interim reports; Q2 = H1 − Q1 and Q4 = FY − 9M (`is_derived=true`).
In interim reports the income statement `thstrm_amount` is the 3-month figure and `thstrm_add_amount` the
year-to-date cumulative; `frmtrm_q_amount` / `frmtrm_add_amount` are the prior-year quarter / YTD comparatives.
Cash-flow rows in interim reports are YTD cumulative (`*_ytd` columns). Balance-sheet columns are period-end.

| Column | Description |
|---|---|
| period | 2025Q1, 2025Q2, 2025Q3, 2025Q4 |
| is_derived | true for Q2 (H1 − Q1) and Q4 (FY − 9M) |
| *_3m / *_ytd | 3-month and year-to-date cumulative figures (KRW) |
| *_prior_year_3m / *_prior_year_ytd | prior-year same quarter / same YTD |
| *_yoy_pct | 3-month vs prior-year same quarter |
| *_qoq_pct | 3-month vs previous quarter 3-month figure |
| *_margin_3m_pct | margin on the 3-month figure |
| operating_cash_flow_ytd, investing_cash_flow_ytd, financing_cash_flow_ytd, capex_ytd, free_cash_flow_ytd | YTD cash flow items |

## disclosures_90d.csv

Window 2026-09-21 .. 2026-12-19 (90 days). One row per disclosure (rcept_no is the primary key).
Note: the English Open DART `list.json` response returns corp_code, corp_name, stock_code, corp_cls, report_nm,
rcept_no, flr_nm, rcept_dt and rm only — it does not include the Korean API's `pblntf_ty`. Event classification is
therefore derived from the official English report_nm plus the rm code (a trailing C marks a corrected filing).

| Column | Description |
|---|---|
| filed_date | Filing date (YYYY-MM-DD) |
| event_type | Primary English event type (see enum below) |
| tags | Semicolon-separated English tags (may contain several) |
| is_amendment | true when the title is marked [Corrected ...] or the DART code ends in C |
| title_en | Official English disclosure title as returned by Open DART list.json (some product names remain Korean) |
| title_has_korean | true when title_en contains Korean characters |
| filer_name | Filing party name as returned by Open DART |
| summary_en | One-sentence factual template summary (no advice, no valuation) |
| url_en / url_kr | Source filing viewer links |
| structured_api | DS005 endpoint used for structured enrichment (if any) |
| structured_json | Structured fields with English keys; values may be as filed (some Korean) |

Event types (20): `earnings_release`, `dividend`, `shareholder_meeting`, `treasury_stock_acquisition`, `treasury_stock_disposal`, `capital_reduction`, `capital_increase`, `bond_issuance`, `securities_filing`, `merger_acquisition`, `largest_shareholder_change`, `insider_holding_report`, `supply_contract`, `related_party_transaction`, `debt_guarantee`, `stock_options`, `ir_event`, `periodic_report`, `audit_opinion`, `other_disclosure`

## Statement normalization rules

- Income statement: `sj_div=IS` when filed, otherwise `CIS` (single-statement filers, 290 of 350 companies).
- Account matching: exact IFRS/DART `account_id` first, then exact English/Korean `account_nm` alias on rows without a standard IFRS code.
  `dart_OperatingIncomeLoss` and `ifrs-full_ProfitLossFromOperatingActivities` both map to `operating_income`.
- `sector_schema=financial` (14 companies): banks, securities, cards, financial holdings and finance companies have no
  IFRS `Revenue` line; `revenue` is null and operating income / net income / balance sheet / cash flow are provided.
- `sector_schema=insurance` (6 companies): IFRS 17 `Insurance revenue` (`ifrs-full_InsuranceRevenue`) is used as revenue.
- Korean account names in the source (328 companies file Korean `account_nm` even on the English host) are kept
  only in the canonical `original_kr` field; all canonical labels are English.
- Values are exact integers in KRW; no currency conversion, no per-share scaling, no stock price or market-cap data.

## Disclaimer

Not investment advice. This dataset consists of factual, historical information reproduced and normalized from public disclosure filings. It does not contain recommendations, ratings, forecasts, price targets, or trading signals. The FSS does not guarantee the accuracy or completeness of the source data. Source: FSS Open DART (opendart.fss.or.kr / engopendart.fss.or.kr).
