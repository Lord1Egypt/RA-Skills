# Structured address report

| Result | Addresses |
|---|---|
| already structured | 1 |
| hybrid | 1 |
| review | 1 |
| structured | 14 |

## Message versions

| File | Message | PostalAddress |
|---|---|---|
| pacs008.xml | pacs.008.001.08 | PostalAddress24 or later |

## Needs a person

| Source | Ref | Name | Original | Why |
|---|---|---|---|---|
| beneficiaries.csv | B014 | Vague Holdings | Somewhere vague | no country found: Ctry is required (add a country column, a BIC or --country-hint) |

## Check these

Converted, but partly guessed: medium confidence or hybrid. Check what was guessed before sending.

| Source | Ref | Name | Original | Result | What was guessed |
|---|---|---|---|---|---|
| pacs008.xml | 3:CdtTrfTxInf/Cdtr | Okafor GmbH | Hinterhaus, 2. Hof \| Hauptstraße 12a, 10115 Berlin | hybrid, medium | left in AdrLine 1: Hinterhaus, 2. Hof; read as StrtNm=Hauptstraße, BldgNb=12a, PstCd=10115, TwnNm=Berlin, Ctry=DE |

## Rules applied

- Every postal address needs at least the town (TwnNm) and country (Ctry) in their own elements.
- Structured: no AdrLine at all. Hybrid: town and country structured plus at most two AdrLine of 70 characters, without repeating the structured data.
- Swift planned to stop accepting fully unstructured addresses in CBPR+ from 14 November 2026; on 27 August 2026 it postponed that step, and the new date was due by December 2026. Market infrastructures set their own dates, so check with your bank or scheme.

Check high-volume or unusual countries with a sample before sending payments. This converts data; it doesn't verify that an address exists.

Rewritten messages: `pacs008-structured.xml`
