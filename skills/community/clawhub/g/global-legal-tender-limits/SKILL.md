---
name: global-legal-tender-limits
description: Offline statutory legal tender acceptance limits and retail cash/AML ceiling checker covering 259 ISO 3166 jurisdictions, 155 ISO 4217 currencies, and 46 G20/major economies (CC BY 4.0). Uses exact Decimal arithmetic via stdlib Python with zero network calls. Triggers: legal tender, cash limit, coin cap, AML cash ceiling, payment validation, POS compliance, EU 50-coin cap, ISO 4217.
version: 1.0.1
license: MIT
homepage: https://www.86hc.com/en/open-data
---

# Global Legal Tender & Cash AML Limits Validator (`259` Jurisdictions)

100% **offline**, zero-network statutory reference and `Decimal` payment validator covering:
- **259 jurisdictions** (`249` ISO 3166-1 countries/territories + `10` subdivisions & monetary unions)
- **155 / 155 active circulating ISO 4217 fiat currencies** (incl. Bulgaria's `2026-01-01` `BGN → EUR` transition)
- **`3,435` effective statutory denomination rules** (`1,961` direct rules + `105` monetary union inheritance links)
- **46 economies (`100%` G20) retail cash-acceptance mandates & AML cash ceilings** (strictly distinguishing `in_force` vs `enacted_pending` and `<` vs `≤`)

Compiled from official primary statutes (`CC-BY-4.0` data / `MIT` code) with **zero external dependencies and zero outbound network requests**.

---

## 1. Quickstart (Pure Offline Python 3 Stdlib)

```bash
# Look up all effective banknote/coin caps and retail/AML policy for Hong Kong (HKD)
python3 scripts/check_legal_tender.py lookup --jurisdiction HK --currency HKD

# Validate a Euro payment in Germany with 51 × €0.50 coins (exceeds EU 50-coin combined cap)
python3 scripts/check_legal_tender.py check --jurisdiction DE --currency EUR --coin 0.50:51 --include-policy

# Validate a French cash payment with AML threshold advisory (≤ €1,000 in force)
python3 scripts/check_legal_tender.py check --jurisdiction FR --currency EUR --banknote 500:3 --include-policy

# List mandatory consumer cash-acceptance & AML limits currently in force or enacted pending
python3 scripts/check_legal_tender.py policies --status in_force
python3 scripts/check_legal_tender.py policies --status enacted_pending
```

---

## 2. Six High-Frequency Edge Cases Handled Deterministically

1. **2026 Mandatory Consumer Cash Acceptance**: Australia (`AUD 500` at major supermarkets/fuel, eff. `2026-01-01`), Sweden (`SEK 5,920` / `25` coins, eff. `2026-07-01`), and Norway (`NOK 20,000`).
2. **Bulgaria Euro Accession (`BG`)**: Switched `BGN → EUR` on `2026-01-01`, inherits the EU 50-coin cap, national cash ceiling `< €5,112.92`.
3. **UK Four-Nation Divergence (`GB-ENG` vs `GB-SCT` / `GB-NIR`)**: Bank of England notes are unlimited legal tender in England & Wales only; Scottish and Northern Ireland notes are not statutory legal tender even locally.
4. **India `₹1` Banknote Classification (`IN`)**: Under Section 2(a) of the *Coinage Act, 2011*, the `₹1` note shares the `₹1,000` combined coin cap.
5. **Combined vs Per-Denomination Coin Caps (`EU` vs `JP`)**: Eurozone caps `50` coins **combined per transaction**; Japan caps `20` coins **per denomination**.
6. **EU AMLR `€10,000` Countdown (`2027-07-10`)**: Correctly flagged as `enacted_pending` rather than `in_force`, distinct from active national limits (France `≤ €1,000`, Spain `≤ €1,000`, Greece `≤ €500`, Netherlands `< €3,000`).

---

## 3. Data Provenance & Security Guarantee

- **Plain-text auditable data (`data/`)**: `legal_tender_effective.csv`, `cash_acceptance_policies.csv`, `countries.json`, `country_currencies.json`. No opaque binary files.
- **Zero network access**: `scripts/check_legal_tender.py` imports only Python stdlib modules (`argparse`, `csv`, `decimal`, `json`, `pathlib`, `sys`, `collections`).
- **Legal disclaimer**: This dataset provides structured reference summaries of primary statutes for software engineering and compliance research. It does not constitute formal legal advice; always verify the linked official statute for high-value settlements.

---

## 4. Open Data Links & Operator Disclosure

- **Open Data Hub**: [86HC Non-Commercial Open Data Hub](https://www.86hc.com/en/open-data) · [Corporate Due Diligence Hub](https://www.86hc.com/en/due-diligence)
- **GitHub Repository**: [github.com/86hc-compliance/global-legal-tender-limits](https://github.com/86hc-compliance/global-legal-tender-limits)
- **Archival Concept DOI (Zenodo)**: [doi:10.5281/zenodo.25626666](https://doi.org/10.5281/zenodo.25626666)
- **Maintainer**: **HC BUSINESS LIMITED** (`CR No.: 2442486`, `BRN/UBI: 66820292`, Hong Kong TCSP Licence `TC006431`).
