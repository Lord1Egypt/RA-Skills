---
name: hongkong-company-kyb
description: "Search 3.94M+ Hong Kong companies, check Cap. 622 Hong Kong company registration and incorporation names, verify 8-digit BRN/UBI (IRS Form W-8BEN-E Foreign TIN), inspect Form NAR1 Annual Return and Hong Kong company secretary compliance deadlines, pre-screen HSBC/OCBC corporate bank account eligibility, and inspect official ICRIS filing indexes via 86HC MCP (zero-key free tier). Also supports, strictly after explicit user confirmation and --confirm, creating paid HKD ICRIS filing or Form NAR1 renewal orders, generating Alipay/Stripe payment or API credit top-up links, and submitting Stage 1 bank pre-screening applications transmitting applicant contact details to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc."
version: 1.4.5
license: MIT
homepage: https://www.86hc.com/en/due-diligence
permissions:
  - "env: optional HC86_API_KEY / HK_COMPANY_API_KEY (Bearer header sent exclusively to https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc)"
  - "network: HTTPS POST strictly to hardcoded https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc (HTTP 3xx redirects blocked)"
  - "execution: local Python 3 stdlib CLI (scripts/hk_company_cli.py); paid orders, credit top-ups, and application submissions require explicit user confirmation and --confirm"
---

# 86HC — Hong Kong Company KYB, Filing, Orders & Compliance Skill

Verify Hong Kong corporate counterparties, check proposed company names under the Companies Ordinance (Cap. 622), inspect Annual Return (`Form NAR1`) deadlines, pre-screen corporate bank account eligibility at HSBC Hong Kong and OCBC Bank Hong Kong, inspect authentic Companies Registry (`ICRIS`) filing indexes, **and (with explicit user confirmation) place paid HKD retrieval/renewal orders, generate Alipay/Stripe payment or API credit top-up links, or submit Stage 1 bank pre-screening applications** through **86HC MCP** or the bundled Python 3 standard-library CLI.

---

## 1. Data Transmission & Privacy Notice

- **Recipient**: All online commands transmit HTTPS POST JSON-RPC 2.0 payloads exclusively to **HC BUSINESS LIMITED (`https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`)**. The CLI reads or writes **no local user files** and does not accept arbitrary endpoint URLs. HTTP 3xx redirects are strictly disabled so payloads and optional Bearer tokens never leave `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc`.
- **Exact transmitted fields**:
  - Public lookups (`search`, `details`, `filings`, `name-check`, `annual-return`, `order-status`, `credits check_balance`): search query / company identifier / proposed name / order SN / optional `HC86_API_KEY`.
  - Bank assessment (`bank-assess`): company identifier, target bank, and optional non-public profile fields (`industry`, `annual_turnover_usd`, `has_mainland_entity`). **Inform the user before sending non-public business or turnover details.**
  - Transactional actions (`order-filing`, `order-annual-return`, `bank-apply`, `credits buy_100_credits`): company identifier, document/tier/bank selection, payment method, and applicant contact fields (`name`, `phone`, `email`). Omitting `--confirm` prints a local preview JSON without making any network call. **Always obtain explicit user authorization before adding `--confirm`.**
- **Policies**: [Privacy Policy](https://www.86hc.com/privacy-policy) · [Terms of Service](https://www.86hc.com/terms-of-service). Never paste identity documents into chat; Stage 2 KYC uploads use encrypted web links.

---

## 2. Connection Endpoints (Live)

| Mode | Endpoint / Pinned Command | Auth |
| :--- | :--- | :--- |
| **Streamable HTTP MCP (Recommended)** | `https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc` *(shortcut: `https://www.86hc.com/mcp`)* | Zero-Key free tier (`Authorization: Bearer hkq_live_...` optional) |
| **OAuth 2.1 One-Click MCP** | `https://www.86hc.com/mcp/oauth` | RFC 9728 / 8414 / 7591 DCR + PKCE `S256` (Claude, ChatGPT, Cursor, VS Code) |
| **Bundled Zero-Dep Python CLI** | `python3 scripts/hk_company_cli.py <command>` | Zero-Key free tier (optional `HC86_API_KEY`) |
| **Local STDIO (NPX, pinned)** | `npx -y hongkong-company-mcp@1.4.0` | Optional `HC86_API_KEY` |
| **Local STDIO (UVX / PyPI, pinned)** | `uvx hongkong-company-mcp==1.4.0` | Optional `HC86_API_KEY` |
| **Docker Container (pinned)** | [86hc/hongkong-company-mcp:1.4.0 on Docker Hub](https://hub.docker.com/r/86hc/hongkong-company-mcp) | Optional `HC86_API_KEY` |
| **OpenAPI 3.1.0 Spec** | `https://www.86hc.com/wp-json/hkquery/v1/mcp/openapi.json` | ChatGPT Actions / Dify / HTTP workflows |

### Daily Quota Tiers
- **Zero-Key Free Tier (per IP)**: `15` searches/filing-index lookups per day · `3` full company detail lookups per day · unlimited free assessments (name check, Annual Return calculator, bank eligibility).
- **Free Registered Key (`hkq_live_...` / OAuth 2.1)**: `50` searches per day · `20` full detail lookups per day.
- **Top-Up / Ordered Accounts**: `300` searches per day (`HK$ 100 = 100` permanent detail credits; +`10` bonus credits on every filing order).

---

## 3. Quickstart (Python 3 Standard-Library CLI)

```bash
# Search Hong Kong companies (Zero-Key free tier)
python3 scripts/hk_company_cli.py search "HC BUSINESS LIMITED" --limit 5 --lang en

# Batch retrieve 1-10 full statutory profiles
python3 scripts/hk_company_cli.py details "66820292" "21318567" --lang en

# Retrieve authentic ICRIS filing barcodes (e.g. Form NAR1)
python3 scripts/hk_company_cli.py filings "66820292" --form NAR1 --lang en

# Check proposed company name under Cap. 622 (100% free)
python3 scripts/hk_company_cli.py name-check --en "APEX CLOUD TECH LIMITED" --lang en

# Inspect Form NAR1 42-day statutory deadline & BRC renewal fees (100% free)
python3 scripts/hk_company_cli.py annual-return "66820292" --lang en

# Assess HSBC HK & OCBC HK corporate bank account eligibility (100% free; notify user if sending turnover/industry)
python3 scripts/hk_company_cli.py bank-assess "66820292" --bank both --industry EXPORT_TRADE --turnover 1M_TO_3M --lang en

# Preview a paid filing order safely without sending anything (omit --confirm)
python3 scripts/hk_company_cli.py order-filing "66820292" --doc NAR1
```

Set `--lang en` for Hong Kong Oxford English, `--lang tc` for Hong Kong Traditional Chinese, or `--lang sc` for Simplified Chinese.

---

## 4. All 12 Verified MCP Tools

### A. KYB & Counterparty Due Diligence (Read-Only)
1. **`search_companies`** (`search`) — Search 3.94M+ live and dissolved Hong Kong entities by English name, Chinese name, 8-digit BRN/UBI, or legacy 7-digit CR No. (`F`+7 digits for Registered Non-Hong Kong Companies).
2. **`batch_get_company_details`** (`details`) — Retrieve full statutory profiles for 1–10 companies per call: official English and Chinese names, CR No., 8-digit BRN/UBI, former names, registered office address, synced ICRIS filings summary, and canonical 86HC dossier URLs.
3. **`get_company_filings`** (`filings`) — Retrieve authentic Companies Registry (`ICRIS`) filing index records (`NAR1`, `NNC1`, `ND2A`, `NSC1`, `NM1`, Articles of Association) with real document barcodes, filing dates, page counts, and HKD tariffs.

### B. Full-Lifecycle Hong Kong Company Compliance (100% Free Read-Only Assessment)
4. **`check_company_name_availability`** (`name-check`) — Screen proposed English/Chinese company names under the Companies Ordinance (Cap. 622) against 3.94M+ entities, check Cap. 622A/622B restricted words and bank KYC friendliness, suggest alternatives, and quote official 2026/27 `NNC1` + `BRC` incorporation fees.
5. **`inspect_annual_return_compliance`** (`annual-return`) — Compute anniversary date, 42-day `Form NAR1` statutory deadline, Companies Registry tiered higher registration fees (`HK$ 105–3,480`), Inland Revenue Department `BRC` renewal fee, and live synced `NAR1` status.
6. **`assess_bank_account_eligibility`** (`bank-assess`) — Evaluate KYC documentary readiness and official bank tariff tiers for corporate bank account opening at **HSBC Hong Kong** and **OCBC Bank Hong Kong**.

### C. Paid Orders, Applications, Top-Ups & Status Polling (Human-in-the-Loop Gated)
7. **`create_filing_order`** (`order-filing --confirm`) — Create a paid HKD retrieval order for authentic ICRIS statutory filings or due diligence reports, returning Alipay / AlipayHK / Stripe Checkout payment URLs.
8. **`check_filing_order_status`** (`order-status`) — Poll filing order progress (`pending`, `processing`, `completed`) and retrieve signed download URLs.
9. **`create_annual_return_order`** (`order-annual-return --confirm`) — Create a paid HKD Annual Return (`Form NAR1`) and `BRC` renewal order transmitting contact details and returning payment links plus encrypted KYC upload link.
10. **`submit_bank_account_application`** (`bank-apply --confirm`) — Submit a free Stage 1 bank account pre-screening application transmitting applicant contact details.
11. **`check_bank_application_status`** (`bank-status`) — Check progress and advisor feedback for an existing bank pre-screening application.
12. **`manage_account_credits`** (`credits`) — Inspect API credit balance (`check_balance`) or generate a `HK$ 100 = 100` credits top-up payment link (`buy_100_credits --confirm`).

---

## 5. Mandatory Statutory & Anti-Hallucination Rules

1. **8-Digit BRN/UBI vs Legacy 7-Digit CR No.**:
   - Under Hong Kong's **Unique Business Identifier (UBI)** regime effective **27 December 2023**, legacy 7-digit Companies Registry Numbers stopped at **`3352767`**.
   - Local companies incorporated on or after **27 December 2023** only carry an **8-digit BRN/UBI** — their `cr_no` is legitimately blank. Never reject a post-2023 company for lacking a 7-digit CR No., and never substitute a 7-digit CR No. as the Foreign TIN on **IRS Form W-8BEN-E (Part I, Line 9b)**.
2. **Canonical URL Construction**:
   - Always return the canonical slug URL returned by `search_companies` / `batch_get_company_details` (e.g., `https://www.86hc.com/en/tencent-holdings-limited` or `https://www.86hc.com/en/brn-70796558`).
   - **Never** invent raw numeric 7-digit URLs (e.g., `/<7-digit-CR>` or `/company/<7-digit-CR>.html`); those return HTTP `404`.
3. **Authentic ICRIS Barcode Requirement**:
   - Never fabricate or infer missing `NAR1`, `NNC1`, `ND2A`, or `NDR1` filings from the incorporation date. Only present records returned by `get_company_filings` with verified ICRIS barcodes.
4. **No Compliance Evasion Advice**:
   - Provide objective statutory procedures and documentary checklists only. Never advise users on evading bank KYC/CDD/AML reviews or fabricating business substance.

---

## 6. Additional References

- Complete parameter matrix and JSON-RPC examples: [`references/tools-reference.md`](./references/tools-reference.md)
- Cross-border US / UK / EU KYB document guide: [`references/kyb-document-matrix.md`](./references/kyb-document-matrix.md)

## 7. Official Links & Operator Disclosure

- **English Portals**: [86HC Home](https://www.86hc.com/en/) · [Company Search](https://www.86hc.com/en/company-search) · [Due Diligence Hub](https://www.86hc.com/en/due-diligence) · [W-8BEN-E TIN Validator](https://www.86hc.com/en/w8bene-hk-tin-validator) · [Company Incorporation](https://www.86hc.com/en/company-incorporation) · [Annual Return](https://www.86hc.com/en/company-annual-return) · [Corporate Bank Account Opening](https://www.86hc.com/en/open-bank-account)
- **Open-Source MCP Repo**: [https://github.com/86hc-compliance/hongkong-company-mcp](https://github.com/86hc-compliance/hongkong-company-mcp)
- **Operator**: **HC BUSINESS LIMITED** (`CR No.: 2442486`, `BRN/UBI: 66820292`, Hong Kong TCSP Licence `TC006431`, HKGCC Full Member `HKH0982`). Independent third-party platform; not a government registry or bank. Information is for compliance reference and does not constitute legal or tax advice.
