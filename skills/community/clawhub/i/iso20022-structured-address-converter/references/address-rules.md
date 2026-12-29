# ISO 20022 postal address rules (checked 22 December 2026; message versions added 29 December 2026)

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

## Older message versions: PostalAddress6

The table above is PostalAddress24 (and later). Older message versions use PostalAddress6, which has only AdrTp,
Dept, SubDept, StrtNm, BldgNb, PstCd, TwnNm, CtrySubDvsn, Ctry and up to 7 AdrLine. It has no BldgNm, Flr, PstBx,
Room, TwnLctnNm or DstrctNm, so writing those into a PostalAddress6 message makes it fail schema validation.

The skill reads the version from the namespace of each `PstlAdr` and treats these as PostalAddress6:

| Message | PostalAddress6 up to and including | PostalAddress24 or later from |
|---|---|---|
| pain.001 | pain.001.001.08 | pain.001.001.09 |
| pain.008 | pain.008.001.07 | pain.008.001.08 |
| pacs.008 | pacs.008.001.07 | pacs.008.001.08 |
| pacs.009 | pacs.009.001.07 | pacs.009.001.08 |
| pacs.004 | pacs.004.001.07 | pacs.004.001.08 (assumption, see below) |

These boundaries follow the ISO 20022 maintenance release that introduced PostalAddress24 (2019). They are the
skill's assumption, not checked against every published schema: pacs.004.001.08 in particular is treated as
PostalAddress24 without certainty. Any other message (camt, head, other pain and pacs messages) is assumed to use
PostalAddress24 or later, and the report says so. If your schema says otherwise, run with `--postal-address 6` (or
`24`) to force it.

For PostalAddress6 the parts it has no element for go into an AdrLine, in the words of the original address where
the skill has them ("Postfach 10 11 22", "Ste 3300"), and the result counts as hybrid. The skill keeps to the
2-line hybrid limit even though PostalAddress6 allows 7 lines, and `--mode structured` sends such addresses to
review. Scheme rules for older versions (for example SEPA's) may restrict the address further; check them.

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
