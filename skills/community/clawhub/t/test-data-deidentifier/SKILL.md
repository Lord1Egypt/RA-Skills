---
name: test-data-deidentifier
description: De-identify related tables (CSV, JSON or Excel) for test or analytics use, with consistent pseudonyms that keep joins working, scrubbed free text and a leak and re-identification check.
summary: "De-identify related CSV, JSON or Excel tables with consistent pseudonyms that keep joins working, scrub personal data from free text, and prove no original value is left."
version: "1.2.2"
license: MIT
tags: ["privacy", "test-data", "data-engineering", "gdpr", "pii", "qa"]
keywords: ["de-identification", "pseudonymisation", "PII masking", "test data", "referential integrity", "data masking", "GDPR", "k-anonymity", "synthetic test data", "anonymise CSV", "JSON Lines", "Excel", "Presidio", "free text redaction"]
use_cases:
  - "Make a safe copy of production tables for testing without breaking joins"
  - "Mask names, emails, phones, SSNs, NI numbers, cards and IBANs with realistic fake values"
  - "Scrub personal data out of support notes and other free text"
  - "Prove to a data protection officer that no original personal value is left"
  - "Measure re-identification risk from birth dates, postcodes and gender"
---

# Test Data De-identifier

For developers, QA and data teams, data protection officers and analysts who need realistic copies of production
data (customers, accounts, cards, tickets, claims, payroll) without the personal data. You profile the tables,
review a plan, apply consistent format-preserving pseudonyms with a secret key, and prove the result: no original
personal value left anywhere, every join still matching, and a re-identification risk measure. You produce
pseudonymised data and say so: it is not anonymous in the legal sense while the key exists.

Scripts (standard-library Python 3.8+):
- `scripts/profile_pii.py`: detects personal data per column (by values and names), PII inside free text, and
  join keys across tables; writes `plan.json`.
- `scripts/deidentify.py`: applies the plan with a keyed hash, so the same value maps the same way in every table.
- `scripts/risk_report.py`: checks the output against the originals and fails on any leak, broken join or
  changed row count; reports k-anonymity on quasi-identifiers.
- `scripts/convert_tables.py`: turns JSON, JSON Lines and Excel tables into CSVs for the steps above, and turns the
  de-identified CSVs back into the original format (nesting, nulls and value types kept).

## 1. Profile

```bash
python3 scripts/profile_pii.py customers.csv accounts.csv tickets.csv --out plan.json
```

Give it delimited text directly: comma, semicolon, tab or pipe separated, in UTF-8 (with or without BOM),
UTF-16 or Windows-1252/Latin-1. The output keeps each file's encoding, delimiter, quoting and line endings. Column
names are understood in English, German, French, Spanish, Italian and Dutch. For JSON, JSON Lines or Excel, convert
first, run every step on the CSVs, then convert back:

```bash
python3 scripts/convert_tables.py to-csv users.jsonl orders.json hr.xlsx --out work/
python3 scripts/profile_pii.py work/*.csv --out plan.json      # ... deidentify.py, risk_report.py as below
python3 scripts/convert_tables.py back deidentified/ --formats work/formats.json --out final/
```
Nested fields become dotted columns (`profile.name.first`); lists of records stay as JSON text in one column, so
review those as free text. Excel output keeps values only, not formatting or formulas. Run the profiler on all the
tables that join together in one go, so join keys are found. Null markers (NULL, N/A, empty) are left as they are.

## 2. Review the plan (the important step)

Read every column in `plan.json` with `references/pii-types.md` and `references/actions.md`. Fix what the
profiler got wrong; it guesses from names and samples:
- Personal data it missed (e.g. a `contact` column of phone numbers, a `ref` that is really an account number,
  a vehicle registration, a policy number that identifies a person) → set `type` and `action`.
- Over-detection (a product code that looks like a phone number) → `keep`. Columns of plain 5-digit numbers are
  only treated as ZIP codes when the column name says so; check any real ZIP column without such a name.
- Free text (notes, comments, descriptions) → `scrub_text`, or `redact` or `drop` if it can't be trusted.
  `scrub_text` replaces the names, emails and phones found in other columns, plus what `scripts/text_pii.py` finds
  by pattern: names after a title or cue ("Mr", "my name is", "spoke to", speaker labels), phones, IBANs, IPs,
  addresses, ages, birth dates, postcodes and ID numbers after a label. On Presidio's labelled test sentences
  (templates it wasn't tuned on) it removed 78% of direct identifiers when the people were also in a name column,
  and 48% when they weren't, changing about 1% of other words. Names with no cue are what it misses most, so
  for notes about third parties consider adding Presidio (below) or redacting.
- Optional: if Microsoft Presidio is installed (`pip install presidio-analyzer` and a spaCy model), add
  `"presidio": {"model": "en_core_web_lg", "threshold": 0.5}` to the top of plan.json and scrub_text uses it as
  well. In the same test, the two together removed 79% even with no name column (Presidio alone 63%), at the cost of
  changing more ordinary words (about 6%). Existing Presidio column decisions can be shared both ways:
  `python3 scripts/presidio_bridge.py export plan.json` writes a presidio-structured entity mapping, and
  `python3 scripts/presidio_bridge.py import mapping.json --plan plan.json --out plan.json` reads one in.
- Join keys: columns in the same `domain` are pseudonymised identically. Check every relationship you know of is
  in `joins`; give columns that must match the same `domain` value.
- Quasi-identifiers: mark `"quasi": true` on columns that could single people out in combination (birth date,
  postcode, gender, job title, rare diagnosis…), and generalise them (`age_band`, `generalise_postcode`,
  `generalise_rare` for one-off values).
- Sensitive (special-category) columns such as health or smoking status: `redact` or `drop` unless the test needs them.
- Dates: `shift_date` moves each person's dates by the same random offset (set `"entity": true` on the column that
  identifies the person in that table); `generalise_date` keeps only the year.
- Anything you're unsure about: choose the safer action and say so.

## 3. Apply

```bash
python3 scripts/deidentify.py plan.json --key-file ../secrets/deid.key --out-dir deidentified/
```

Keep the key file secret and outside the output (the script refuses to put it in the output folder). The same key
reproduces the same pseudonyms, so later refreshes stay consistent; a new key gives unlinkable output.

## 4. Prove it

```bash
python3 scripts/risk_report.py plan.json deidentified/
```

It must print `PASSED`. (Pseudonymised and fake columns are checked by exact comparison with the originals, so a
pseudonymised policy number that happens to look like a phone number isn't reported as a leak.) If it reports a leak, find the column, fix the plan and re-run steps 3 and 4. If it warns
that the smallest quasi-identifier group is below k (default 5), generalise more (years instead of dates, shorter
postcodes, age bands, or drop a column) or say plainly in the summary that some records remain unique.

If Presidio is installed, also run an independent second check over the output's text columns (it ignores this
skill's own fakes and exits 1 if anything remains; treat hits as leads to check, since statistical name detection
also flags ordinary capitalised words):
```bash
python3 scripts/presidio_bridge.py check plan.json deidentified/ --model en_core_web_lg
```

## 5. Summarise

Give the user a short data-handling note: tables and rows processed; each personal-data column and what was done
to it; free-text handling; joins checked; the risk report result (leaks: none; joins unchanged; k-anonymity before
and after); where the key is and who should hold it; and what wasn't covered (images, binary files, columns the
user told you to keep, data outside the files given). Never print original personal values in your reply.

## Works well with

Other skills by the same author, on Agensi:
- **Synthetic Banking Transactions with Labelled Fraud and AML**: to generate realistic banking data from scratch.
- **Synthetic Data Auditor/Quality Tester**: to check the masked or synthetic data is still useful.
