# Cross-Border KYB Statutory Document Matrix (Hong Kong Entities)

Use this reference when advising **US, UK, EU, or APAC** compliance, procurement, finance, and cross-border e-commerce teams on which Hong Kong statutory records satisfy counterparty verification.

## 1. United States (`IRS Form W-8BEN-E`, FinCEN CDD & OFAC Screening)

| Requirement | Hong Kong Statutory Record | Key Statutory Rule |
| :--- | :--- | :--- |
| **Foreign TIN** (`Form W-8BEN-E`, Part I, Line 9b) | **8-digit Business Registration Number (`BRN / UBI`)** under Cap. 310 (omit `-000` branch code) | Since **27 December 2023**, the 8-digit BRN is the Unique Business Identifier (UBI). Never submit the legacy 7-digit Companies Registry Number (`CR No.`) as a tax ID. |
| **25% Beneficial Ownership (UBO) & Control Persons** | Incorporated `>= 1` year: latest **Annual Return (`Form NAR1`, Cap. 622 s.662)**. Incorporated `< 1` year: **`Form NNC1`** + subsequent **`Form ND2A`** | Retrieve only records carrying authentic Companies Registry (ICRIS) barcodes via `get_company_filings`. |
| **Litigation, Winding-Up & Sanctions Screening** | 7-tier Hong Kong Judiciary civil dockets (`HCA`, `DCCJ`), Official Receiver's Office compulsory winding-up petitions (`HCCW`), `Form NM1` charges & 32 regulatory registers | Available via `https://www.86hc.com/en/due-diligence` and `https://www.86hc.com/en/credit-report`. |

## 2. United Kingdom (Companies House Equivalents, UK MLR 2017 & FCA KYB)

| UK Equivalent | Hong Kong Statutory Equivalent |
| :--- | :--- |
| **Confirmation Statement (`CS01`)** | **Annual Return (`Form NAR1`)** (`HK$ 28` statutory document retrieval) |
| **Certificate of Incorporation & `IN01`** | **Certificate of Incorporation (`CI`)** + **`Form NNC1`** + Articles of Association |
| **Certificate of Good Standing** | **Certificate of Continuing Registration** (Companies Registry) + **Practising CPA Certified True Copy (`CTC`)** |
| **Persons with Significant Control (`PSC`)** | **Significant Controllers Register (`SCR`, Cap. 622 Part 12 Div 2A)** — private statutory register maintained by the company (not open to general public inspection) |

## 3. European Union (`AMLD6`, Germany *Handelsregisterauszug*, France *Extrait Kbis*)

Hong Kong maintains corporate registry filings (Companies Registry, Cap. 622) and business/tax registration records (Inland Revenue Department, Cap. 310) separately — there is no single *Extrait Kbis* or *Handelsregisterauszug*. Assemble this three-part equivalent package:

1. **Business Registration Extract (`BRC`, Cap. 310)** — Confirms active commercial registration, 8-digit BRN/UBI, principal place of business, and declared nature of business.
2. **Latest Annual Return (`Form NAR1`, Cap. 622)** *(or `Form NNC1` + `Form ND2A` if `< 1` year)* — Confirms directors, company secretary, issued share capital, and shareholder ownership ratios.
3. **Practising CPA `CTC` + High Court Hague Apostille** — Hong Kong SAR participates in the **1961 Hague Apostille Convention**. Documents certified by an AFRC-regulated Practising CPA and apostilled by the **High Court of Hong Kong** are accepted directly across EU Member States without consular legalization.

## 4. Annual Return (`Form NAR1`) Tiered Late Registration Fees (Cap. 622 s.662)

| Delivery Delay After Incorporation Anniversary | Statutory Registration Fee (Private Company Limited by Shares) |
| :--- | :---: |
| **On time (within 42 days)** | `HK$ 105` |
| **More than 42 days to 3 months** | `HK$ 870` |
| **More than 3 months to 6 months** | `HK$ 1,740` |
| **More than 6 months to 9 months** | `HK$ 2,610` |
| **More than 9 months** | `HK$ 3,480` |

> *Reference: Hong Kong Companies Registry official fee schedule (`https://www.cr.gov.hk`). Statutory fees exclude Inland Revenue Department Business Registration Certificate (`BRC`) renewal fees and optional professional filing service fees.*
