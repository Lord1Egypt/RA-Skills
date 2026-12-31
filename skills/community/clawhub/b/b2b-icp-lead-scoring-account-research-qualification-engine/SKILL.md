---
name: b2b-icp-lead-scoring-account-research-qualification-engine
description: Zero-dependency offline B2B ICP lead-scoring, account-research qualification, and CRM pipeline hygiene engine using exact Decimal math. Scores accounts 0-100 across firmographics, technographics, buying-committee personas, and intent signals, audits batches against 6 RevOps rules (ICP-001 to ICP-006), and exports ranked Markdown briefs, JSON, and CRM-ready CSVs.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# B2B ICP Lead-Scoring & Account Qualification Engine

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Revenue Operations (RevOps) and B2B sales qualification engine. Scores inbound and outbound target accounts (`0-100`) using exact `decimal.Decimal` math across firmographic fit, technographic overlap, buying-committee coverage, and active buying signals, while auditing CRM lead batches against 6 deterministic pipeline hygiene rules (`ICP-001` to `ICP-006`).

## Capabilities
1. **4-Pillar Weighted ICP Fit & Intent Scoring (0-100):**
   - **Firmographic Fit (40 pts):** Industry match, employee headcount range, annual revenue range, and target geography.
   - **Technographic Fit (20 pts):** Overlap with required and preferred tools in the account's tech stack.
   - **Buying-Committee Coverage (20 pts):** Presence of Economic Buyer / Champion personas and verified corporate email domains.
   - **Intent & Buying Signals (20 pts):** Funding rounds, leadership hiring, expansion, or product-intent triggers.
2. **Automatic Tier Routing & Weighted Pipeline Math:** Classifies every account into `Tier 1 (AE Fast-Track)`, `Tier 2 (SDR Outbound)`, `Tier 3 (Nurture)`, or `Disqualified`, and computes total and weighted pipeline ACV using exact `Decimal` arithmetic.
3. **6 Deterministic RevOps Hygiene Rules (`ICP-001` to `ICP-006`):**
   - `ICP-001` (**CRITICAL**, `-25` pts): Duplicate account domains in batch (CRM collision risk).
   - `ICP-002` (**HIGH**, `-15` pts): Free webmail email addresses on Tier 1/2 accounts.
   - `ICP-003` (**HIGH**, `-15` pts): Single-threaded Tier 1 account (missing multi-threading or Economic Buyer).
   - `ICP-004` (**MEDIUM**, `-10` pts): Stale high-priority account (`last_touch_days_ago > 14` with active intent).
   - `ICP-005` (**MEDIUM**, `-10` pts): Missing core firmographics (employee count or revenue missing/zero).
   - `ICP-006` (**LOW**, `-5` pts): Sub-threshold ACV below `min_target_acv_usd` assigned to Tier 1/2.
4. **Auto-Generated Account Research Briefs:** Generates tailored outreach hooks, discovery angles, and SLA routing recommendations for every qualified account.
5. **Multi-Format Exports:** Outputs `icp_report.md`, `icp_report.json`, and CRM-importable `icp_scored_leads.csv`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample ICP & Accounts Input
```bash
python3 app.py --init-sample icp_batch.json
```

### Score Accounts & Export Markdown, JSON, and CSV
```bash
python3 app.py --input icp_batch.json --output-md icp_report.md --output-json icp_report.json --output-csv icp_scored_leads.csv
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `csv`, `dataclasses`, `decimal`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the explicitly supplied `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
