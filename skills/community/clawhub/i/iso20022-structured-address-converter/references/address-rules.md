# ISO 20022 postal address rules (checked 22 December 2026)

## Three formats

| Format | What it holds | Status |
|---|---|---|
| Fully structured | Each part in its own element; no AdrLine | Recommended |
| Hybrid | TwnNm and Ctry structured (mandatory); other structured elements allowed; at most 2 AdrLine of up to 70 characters | Accepted |
| Fully unstructured | Only AdrLine | Being removed from CBPR+ |

Minimum in both structured and hybrid: town name (TwnNm) and country (Ctry). Data in AdrLine must not repeat what is
already in structured elements.

## Elements, order and lengths (pacs.008 / CBPR+ PostalAddress)

| Order | Element | Max length |
|---|---|---|
| 1 | AdrTp (address type) | code |
| 2 | Dept | 70 |
| 3 | SubDept | 70 |
| 4 | StrtNm (street) | 70 |
| 5 | BldgNb (building number) | 16 |
| 6 | BldgNm (building name) | 35 |
| 7 | Flr (floor) | 70 |
| 8 | PstBx (PO box) | 16 |
| 9 | Room | 70 |
| 10 | PstCd (postcode) | 16 |
| 11 | TwnNm (town) | 35 |
| 12 | TwnLctnNm (town location) | 35 |
| 13 | DstrctNm (district) | 35 |
| 14 | CtrySubDvsn (state, province) | 35 |
| 15 | Ctry (ISO 3166 alpha-2) | 2 |
| 16 | AdrLine | 70 (each; hybrid max 2) |

Newer message versions add UnitNb and CareOf; the skill doesn't write them, so its output fits the versions in use
in CBPR+ today.

## Timeline

- Swift's community agreed in 2023 that fully unstructured addresses would be removed from CBPR+ with Standards
  Release 2026, from 14 November 2026; hybrid and structured stay.
- On 27 August 2026 Swift postponed all payments changes in that release, the address rule included, after requests
  for more time. It said the new timing would be published by December 2026. Reports at the time said unstructured
  addresses would remain usable until at least November 2027.
- Some market infrastructures (for example Fedwire, TARGET, CHAPS, the EPC's SEPA rulebooks) have their own dates;
  check the scheme and your bank.

Sources: swift.com pages on the removal of unstructured addresses and the SR2026 statement (August 2026); the PMPG
hybrid postal address guidance. Re-check before relying on any date.
