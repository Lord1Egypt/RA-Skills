---
name: b2b-saas-enterprise-security-questionnaire-vsaq-auto-responder
description: Zero-dependency offline B2B SaaS enterprise security questionnaire (SIG Lite, CAIQ, VSAQ) auto-responder and InfoSec deal-readiness auditor using exact Decimal scoring. Matches buyer questions against a verified Trust Knowledge Base with zero hallucinations, flags deal-blocker gaps against 6 rules (SECQ-001 to SECQ-006), and exports client-ready Markdown, JSON, and filled CSV sheets.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# B2B SaaS Security Questionnaire & VSAQ Auto-Responder

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ security sales-acceleration engine for B2B SaaS teams responding to SIG Lite, CSA CAIQ, and Google VSAQ buyer questionnaires. Uses deterministic keyword/token matching and exact `decimal.Decimal` confidence scoring to map incoming security questions strictly to your verified Trust Knowledge Base — never hallucinating compliance claims — while auditing deal-blocker risks against 6 rules (`SECQ-001` to `SECQ-006`).

## Capabilities
1. **Zero-Hallucination Trust KB Matching:** Matches incoming buyer security questions strictly to approved Trust Knowledge Base entries with exact `Decimal` match confidence (`%`), evidence artifact citations, and explicit `NEEDS_SME_REVIEW` escalation for unmatched items.
2. **Deal-Blocker & Coverage Analytics:** Computes auto-resolution rate (`%`), deal-blocker pass/fail counts, and an overall `0-100` InfoSec Deal Readiness Score.
3. **6 Deterministic Questionnaire Readiness Rules (`SECQ-001` to `SECQ-006`):**
   - `SECQ-001` (**CRITICAL**, `-25` pts): Deal-blocker question answered `NO` or left `NEEDS_SME_REVIEW`.
   - `SECQ-002` (**HIGH**, `-15` pts): Auto-resolution coverage falls below `75.00%`.
   - `SECQ-003` (**HIGH**, `-15` pts): Matched Trust KB entry is stale (`last_reviewed_days_ago > 180`).
   - `SECQ-004` (**MEDIUM**, `-10` pts): `YES` control lacks a supporting evidence artifact citation.
   - `SECQ-005` (**MEDIUM**, `-10` pts): `PARTIAL` control answers require compensating-control commentary.
   - `SECQ-006` (**LOW**, `-5` pts): Low-confidence KB matches (`< 40.00%`) need human SME sign-off.
4. **Buyer-Ready Multi-Format Exports:** Generates `security_questionnaire_response.md`, `security_questionnaire_response.json`, and spreadsheet-ready `security_questionnaire_filled.csv`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Security Questionnaire + Trust KB JSON
```bash
python3 app.py --init-sample vsaq_input.json
```

### Auto-Respond & Export Markdown, JSON, and CSV
```bash
python3 app.py --input vsaq_input.json --output-md security_questionnaire_response.md --output-json security_questionnaire_response.json --output-csv security_questionnaire_filled.csv
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `csv`, `dataclasses`, `decimal`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
