# Structured address report

| Result | Addresses |
|---|---|
| already structured | 1 |
| hybrid | 1 |
| review | 1 |
| structured | 14 |

## Needs a person

| Source | Ref | Name | Original | Why |
|---|---|---|---|---|
| beneficiaries.csv | B014 | Vague Holdings | Somewhere vague | no country found (add a country column or hint); Ctry (country) is required |

## Rules applied

- Every postal address needs at least the town (TwnNm) and country (Ctry) in their own elements.
- Structured: no AdrLine at all. Hybrid: town and country structured plus at most two AdrLine of 70 characters, without repeating the structured data.
- Swift planned to stop accepting fully unstructured addresses in CBPR+ from 14 November 2026; on 27 August 2026 it postponed that step, and the new date was due by December 2026. Market infrastructures set their own dates, so check with your bank or scheme.

Check high-volume or unusual countries with a sample before sending payments. This converts data; it doesn't verify that an address exists.

Rewritten messages: `pacs008-structured.xml`
