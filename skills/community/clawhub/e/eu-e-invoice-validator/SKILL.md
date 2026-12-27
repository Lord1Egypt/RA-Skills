---
name: eu-e-invoice-validator
description: Validate EU e-invoices (Factur-X, ZUGFeRD, XRechnung, UBL, CII, Peppol) against the official EN 16931 rules, explain each error in plain words and read the invoice.
summary: "Free EU e-invoice validator: checks Factur-X, ZUGFeRD, XRechnung, Peppol, UBL and CII invoices against the official EN 16931 rules and explains every error in plain words."
version: "1.0.1"
license: MIT
tags: ["e-invoicing", "invoicing", "accounting", "compliance", "vat", "small-business"]
keywords: ["e-invoice validator", "factur-x validator", "zugferd validator", "xrechnung validator", "peppol validator", "en 16931", "ubl invoice", "cii invoice", "facture electronique", "e-rechnung pruefen", "e-invoicing france 2026", "invoice validation"]
use_cases:
  - "A small business in France checks a Factur-X invoice it received from a supplier"
  - "A freelancer tests invoices from new software before sending them to French or German clients"
  - "An accountant checks a folder of supplier e-invoices and gets one summary sheet"
  - "A developer finds out why a platform rejected a UBL or Peppol invoice"
  - "A German supplier checks an XRechnung before sending it to a public buyer"
---

# EU e-invoice validator

Checks an electronic invoice against the official rules and says, in plain words, what is wrong and how to fix it.
Also reads the invoice back as a summary (seller, buyer, lines, VAT, totals, payment details).

- **Formats**: UBL 2.1 invoices and credit notes, UN/CEFACT CII, and Factur-X / ZUGFeRD PDFs (the XML inside the PDF
  is found and checked). XRechnung and Peppol BIS invoices in either syntax. Single files or whole folders.
- **Rules**: the official EN 16931 validation rules published by CEN (the same files national validators use), plus
  the XRechnung rules (Germany) and Peppol BIS Billing rules (Belgium, the Peppol network, Peppol France) when the
  invoice says it follows them. The skill runs those rule files itself, offline; it doesn't rewrite them.
- **France 2026 checks**: the new mandatory mentions (buyer SIREN, category of operation, delivery address, VAT on
  debits), SIREN/SIRET check digits, and the Factur-X profiles accepted under the reform.
- **Always**: IBAN check digits, totals arithmetic, line amounts (quantity x price), and the profile a PDF declares
  in its metadata (missing, or different from the XML).

Use it when someone has received an e-invoice and wants to know whether it's valid or what it says, when a sender's
invoice was rejected by a platform or buyer, or before sending invoices from new software.

## Setup (once)

1. `pip install elementpath` (a pure-Python XPath library; Python 3.9 or later). Reading invoices and the quick
   checks work without it; the official rules need it.
2. Put the official rule files in the skill's `rules/` folder (create it). Download the zips and leave them zipped;
   `references/rules-setup.md` has the details:
   - **EN 16931 (always needed)**: from github.com/ConnectingEurope/eInvoicing-EN16931/releases take the newest
     `validation-1.3.x` release; its source-code zip works, e.g.
     github.com/ConnectingEurope/eInvoicing-EN16931/archive/refs/tags/validation-1.3.17.zip
   - **XRechnung** (German invoices): the newest `xrechnung-3.0.x-schematron-*.zip` from
     github.com/itplr-kosit/xrechnung-schematron/releases
   - **Peppol BIS Billing** (Peppol invoices, Belgium, Peppol France): `PEPPOL-EN16931-UBL.sch` from the Downloads
     section of docs.peppol.eu/poacc/billing/3.0 (its `CEN-EN16931-UBL.sch` also works as the EN 16931 rules for
     UBL); for CII, `PEPPOL-EN16931-CII.sch` from github.com/OpenPEPPOL/peppol-bis-invoice-3 (folder rules/sch)
   If you can't download files, ask the person to download them and attach or save them to that folder.

## Steps

1. **Get the invoice files.** XML or PDF. An ordinary PDF (a scan or a printed invoice) has no structured data: say
   so; it is not an e-invoice.
2. **Run**:
   ```bash
   python3 scripts/validate.py invoice.xml                     # uses rules/ in the skill folder
   python3 scripts/validate.py facture.pdf --rules ~/Downloads/eInvoicing-EN16931-validation-1.3.17.zip
   python3 scripts/validate.py invoices/ --out checks          # a folder: one report each + summary.csv
   ```
   The France 2026 checks run automatically when seller and buyer are in France; add `--france on` when the person
   asks about the French reform for any other invoice. The report then has a "France 2026 mentions" table.
   Exit code: 0 valid, 1 errors, 2 not fully checked, 3 nothing readable.
3. **Read the report** (`<file>-check.md`) and answer:
   - The result first: VALID, NOT VALID, NOT FULLY CHECKED (rules missing, or a profile the rules don't cover) or
     NOT AN E-INVOICE.
   - Each error in plain words, the fix, and who has to make it (usually the sender's invoicing software). Give the
     figures from "Here" for totals errors.
   - Warnings only if they matter; group repeated ones. Notes are information, not problems.
   - Say which findings come from the official rules and which from this skill's own checks (the source in
     brackets after each rule id), since a platform runs only the official ones.
   - For French invoices, use the "France 2026 mentions" table to say what is already fine, not only what's missing.
   - XRechnung messages are in German: translate them.
   - For someone who received the invoice: what to ask the supplier to correct.
4. **If asked what the invoice says**, use the summary at the end of the report.

## What the results mean

- **Errors** come from official rules flagged fatal (a platform or buyer applying the same rules will reject the
  invoice) and from this skill's check-digit checks (IBAN, SIREN, SIRET). Official validators don't check those, so
  an invoice with only a check-digit error passes a platform, but its bank account or identifier is wrong. On a
  received invoice, a bad IBAN can also be fraud: confirm by phone before paying.
- **Warnings** are rules flagged warning, or checks this skill adds (France 2026, PDF metadata, line amounts). Worth
  fixing; not usually a rejection on their own.
- **Notes** are information (for example the VAT due point on a French invoice): nothing to fix unless it's wrong.
- **Factur-X EXTENDED** goes beyond EN 16931, so EN 16931 findings are shown as warnings and the verdict is NOT FULLY
  CHECKED unless the Factur-X EXTENDED rule file is added with `--rules`.
- **Factur-X MINIMUM and BASIC WL** are not full invoices under EN 16931; in France MINIMUM can't be used as an
  invoice and BASIC WL is accepted only for a transition period.
- "Rules that could not be evaluated" means the invoice's structure stopped a rule from running (for example a
  repeated element where one is expected): fix the structure first.

`references/reading-results.md` covers the common errors, codes and the France 2026 mentions.

## Limits

- Not a certificate of compliance. It runs the official rule files; it doesn't check the XML against the XSD
  schemas (element order, data types), PDF/A-3 conformance, digital signatures, or registries (Peppol SMP, the French
  directory, VIES).
- Country rules beyond XRechnung and Peppol (for example Italy's FatturaPA, Poland's KSeF, Spain's Facturae) are
  different formats and aren't covered.
- The France checks follow the DGFiP list of invoice data for the 2026 reform; the AFNOR XP Z12-012 rule set itself
  isn't public, so the platform may check more.

## Works well with

Other skills by the same author, on Agensi:
- **HS Code Lookup & Tariff Classification with CBP Rulings**: for goods crossing a border: check the tariff codes on the invoice lines.
- **Making Tax Digital Quarterly Prep: Sole Traders, Landlords**: for UK sole traders and landlords: the quarterly figures from bank statements.
