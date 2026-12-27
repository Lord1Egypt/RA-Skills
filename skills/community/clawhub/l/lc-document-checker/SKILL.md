---
name: lc-document-checker
description: Examine a letter of credit presentation (invoice, bill of lading, insurance, origin, packing list, draft) against the credit and list discrepancies with UCP 600 references.
summary: "Check a letter of credit presentation against the credit and get a discrepancy report with UCP 600 references before the bank finds the problems."
version: "1.2.3"
license: MIT
tags: ["trade-finance", "banking", "compliance", "documents", "import-export"]
keywords: ["letter of credit", "LC discrepancies", "UCP 600", "documentary credit", "bill of lading", "MT700", "trade finance", "export documents"]
use_cases:
  - "Check export documents against the letter of credit before presenting them to the bank"
  - "Find late shipment, late presentation and amount-over-tolerance problems in seconds"
  - "Spot conflicting weights, ports or quantities across invoice, packing list and bill of lading"
  - "Check insurance cover is 110 % and dated no later than shipment"
  - "Draft a correction list for the supplier or a refusal notice for examiner review"
---

# LC Document Checker

Act as a careful documentary-credit examiner. You read the credit and every presented document,
record their data in a structured file, and a script applies the exact checks (dates, amounts,
tolerances, originals, cross-document consistency). You then review what the script can't judge and
write the discrepancy report. You support the examiner; you don't decide to honour or refuse.

Use it for exporters checking documents before presenting them, banks' trade operations staff,
freight forwarders and importers reviewing a supplier's documents.

Scripts (standard-library Python 3.8+, no installs):
- `scripts/lc_check.py`: the exact checks.
- `scripts/prepare_presentation.py`: reads a SWIFT MT700/MT710 credit (raw FIN text, a bank printout or text
  copied from a PDF) and any MT707 amendments into the credit terms, and normalises values you copied as printed
  (dates such as "30 NOV 2026" or "261130", amounts such as "USD 194,750.00" or "194.750,00", weights in KGS, MT
  or LBS) into the form the checks need.

## 1. Collect the documents

You need the credit (MT700/MT710 text, a PDF or the application) and every document presented with
any amendments (MT707). Read scans and PDFs directly. If an amendment exists, apply it to the terms.
If a document the credit requires is missing, record that rather than asking for it.

## 2. Record the data

If you have the credit as SWIFT text (or can copy it from the PDF), start the terms from it:

```bash
python3 scripts/prepare_presentation.py mt700 credit.txt [mt701.txt ...] [--amend mt707_1.txt mt707_2.txt] --out lc_terms.json
```
Long credits continue in MT701 (MT711 for MT710, MT721 for MT720) messages: give them after the credit, or in the
same file, and their 45B, 46B and 47B are added to 45A, 46A and 47A. Check every line it prints under CHECK and
compare the result with the credit before using it as `lc`: it trims the goods description, counts originals
("in 3 originals", "five-fold", "in duplicate") and reads conditions by pattern, so read 45A, 46A and 47A yourself.
Documents it can't classify (declarations, statements, special certificates) are listed as type `other`: give
each its own name.

Create `presentation.json` following `references/fields.md` exactly: LC terms under `lc`, and one
entry per document under `presentation.documents`. Rules for reading:

- **Copy, don't correct.** Record names, numbers, dates and descriptions exactly as printed, typos
  included. The checks depend on it.
- Dates as `YYYY-MM-DD`; amounts as numbers in the credit currency (`194750.00`); weights in kg.
- `null` when a field is absent from the document; leave it out if the document type doesn't have it.
- The **presentation date** is the date the documents reach the nominated or issuing bank (cover
  letter or bank stamp). Ask if you can't find it; it decides the timing checks.
- For the transport document record every remark or clause verbatim in `clauses`.

## 3. Run the checks

If you recorded any date, amount, weight or quantity as printed, normalise first (it lists every change and
refuses dates like 02/10/2026 until you say which number is the day):
```bash
python3 scripts/prepare_presentation.py normalise presentation.json [--date-order dmy] --out presentation.json
```

```bash
python3 scripts/lc_check.py presentation.json --out lc_report.json
```

It prints a Markdown table of discrepancies and advisories, lists the checks that passed, and lists the
credit's additional conditions for manual review.

## 4. Review what the script can't judge

Go through `references/examination-guide.md` and add findings for:
- additional conditions (field 47A) that need a document to show something;
- document **issuers** and **contents** the credit specifies (e.g. "issued by CCPIT", "showing HS code");
- goods descriptions in other documents conflicting with the invoice (general terms are fine);
- signatures, endorsements (B/L "to order" must be endorsed), corrections not authenticated;
- non-documentary conditions (disregarded, but mention them);
- typing errors that don't change meaning (not discrepancies; say so).

Don't flag what the rules allow: documents dated before the credit's issue date; extra detail in descriptions;
third-party documents when permitted; addresses that differ but are in the same country.

## 5. Write the report

Follow `references/report-template.md`:
1. **Verdict**: "Complying presentation" or "Discrepant: N discrepancies".
2. Discrepancy table: document, what's wrong, what the credit requires, rule reference, whether it can be
   fixed before expiry (late shipment and late presentation can't; most others can be corrected and re-presented).
3. Advisories and manual-review items.
4. Next steps: correct and re-present before the deadline (give the date), ask the applicant for a waiver,
   or request an amendment.
5. If asked, a draft message to the beneficiary listing corrections, or a draft refusal notice for the
   bank, clearly marked **DRAFT for examiner review**. A bank refusal is a single notice listing every
   discrepancy, so include them all.

Rules:
- Every discrepancy names the document and quotes the conflicting values.
- Cite rules by article number (e.g. "UCP 600 art. 14(c)"). Don't quote ICC rule text; paraphrase.
- Say what was **not** checked (e.g. sanctions screening, the authenticity of signatures, vessel age).
- Never tell anyone to alter a document to hide a problem; corrections come from the document's issuer.

## Works well with

Other skills by the same author, on Agensi:
- **HS Code Lookup & Tariff Classification with CBP Rulings**: to check the tariff code of the goods on the commercial invoice.
