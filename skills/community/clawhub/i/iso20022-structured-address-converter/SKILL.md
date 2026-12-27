---
name: iso20022-structured-address-converter
description: Convert unstructured addresses to ISO 20022 structured or hybrid postal addresses for CBPR+ payments. Parses party lists, pacs.008 and pain.001 XML and MT103 fields, and checks the address rules.
summary: "ISO 20022 structured address converter: split free-text addresses into structured or hybrid PostalAddress elements for CBPR+, rewrite pacs.008 and pain.001 XML, and check the address rules."
version: "1.0.0"
license: MIT
tags: ["finance", "banking", "payments", "compliance", "fintech", "data"]
keywords: ["iso 20022 structured address", "cbpr+ address", "hybrid address", "unstructured address removal", "pacs.008 postal address", "pain.001 address", "mt103 to iso 20022", "swift address", "postaladdress24", "payment data quality"]
use_cases:
  - "Convert a beneficiary list to ISO 20022 structured addresses"
  - "Rewrite the addresses in a pacs.008 or pain.001 file"
  - "Check payment messages against the hybrid address rules"
  - "Turn MT103 50K and 59 addresses into structured fields"
  - "Find which customer addresses can't be structured automatically"
---

# ISO 20022 structured address converter

Cross-border payment messages are moving from free-text address lines to structured addresses: street, building
number, postcode, town and country each in their own element. This skill splits existing addresses into those
elements, country by country, rewrites payment XML, and checks every address against the structured and hybrid
rules. Runs offline with the standard library; nothing is uploaded.

- **Reads**: CSV party or beneficiary lists (address line columns, or already-split columns), any ISO 20022 XML
  with `PstlAdr` (pacs.008, pacs.009, pain.001, pain.008...), and SWIFT MT103 fields 50K/50F and 59/59F.
- **Parses** addresses for the UK, US, Canada, Australia, New Zealand, Ireland, Singapore, India, Japan, South Africa,
  the UAE, Germany, Austria, Switzerland, France, Belgium, Luxembourg, the Netherlands, Spain, Portugal, Italy,
  Poland, the Nordics, Czechia, Greece, Turkey, Mexico and Brazil: house number before or after the street,
  postcode before or after the town, US states, Canadian provinces and Australian states, PO boxes, floors, flats,
  suites and building names. Country comes from the address, a country column, or the BIC.
- **Decides** per address: **structured** (everything fits a field), **hybrid** (town and country structured, the
  rest in at most two 70-character address lines), or **review** (no town or country; a person decides).
- **Checks** every address: town and country present, valid country code, at most two address lines in hybrid,
  field lengths, structured data not repeated in address lines, characters outside the Latin alphabet.
- **Writes**: `addresses.csv` (original, result, confidence, every field, issues), `<file>-structured.xml` for XML
  inputs (elements in schema order; address type, department and existing structured elements kept), and
  `address-report.md` (counts, the review queue, the rules).

Use it when a bank, payment service, treasury team or software vendor needs to clean beneficiary and customer
address data for ISO 20022, prepare for the end of unstructured addresses, or check payment files before sending.

## Steps

1. **Ask what the data is**: a party list (CSV), payment messages (XML) or MT103 text, and the country of most
   parties if the data doesn't say (`--country-hint`).
2. **Convert.**
   `python scripts/iso_address.py beneficiaries.csv --out structured`
   `python scripts/iso_address.py payments.xml --out structured --mode auto`
   `--mode structured` sends anything that doesn't fully fit to review; `--mode hybrid` writes hybrid addresses
   (street in an address line) where a scheme or bank prefers them.
3. **Read `address-report.md`**: the counts, then the "Needs a person" table (no town, no country, text that
   doesn't fit). Medium-confidence rows in the CSV deserve a look in bulk data.
4. **Hand over** the CSV and rewritten XML; recommend a sample check per country before using them for payments.

## Rules

- It converts what's there; it can't check an address exists or is the party's current address.
- Never invent a town, postcode or country. Missing pieces go to review.
- Timing changes: Swift postponed the CBPR+ removal of unstructured addresses on 27 August 2026 (it had been set
  for 14 November 2026) and said it would publish a new date by December 2026; market infrastructures and banks set
  their own dates. `references/address-rules.md` has the details and the date it was checked.

## Files

- `scripts/address_parse.py`: country rules (postcodes, street and number order, states), floors, units, PO boxes.
- `scripts/iso_address.py`: CSV, XML and MT103 handling, structured/hybrid decision, rule checks, outputs.
- `references/address-rules.md`: the structured and hybrid rules, element lengths, order, and the timeline.
- `examples/party_list/`: an invented beneficiary CSV and pacs.008 message with their results.

## Works well with

Other skills by the same author, on Agensi:
- **Lc Document Checker**: for trade documents behind cross-border payments.
- **Synthetic Banking Data**: realistic test parties and payments for checking a payment pipeline.
