---
name: hs-code-lookup-tariff-classification
description: HS code lookup and US tariff classification. Classify products to 10-digit HTS codes from the official USITC schedule, with GRI reasoning, checked CBP rulings and duty rates.
summary: "HS code lookup and tariff classification: classify products to 10-digit US HTS codes with General Rules reasoning, checked CBP rulings and duty rates."
version: "1.0.2"
license: MIT
tags: ["customs", "trade", "import", "tariffs", "ecommerce", "compliance"]
keywords: ["hs code lookup", "hts code", "tariff classification", "harmonized tariff schedule", "customs classification", "import duty", "cbp rulings", "hs code finder", "customs broker", "tariff code", "section 301", "shopify hs code"]
use_cases:
  - "An online seller finds the HTS code for a new product from its description"
  - "An importer classifies a whole catalog export from Shopify, Amazon or WooCommerce"
  - "A broker checks the codes on a commercial invoice"
  - "A compliance lead audits the codes already in use and the duty difference of each fix"
  - "A sourcing manager checks the duty rate and Section 301 footnotes before ordering"
---

# HS Code Lookup and Tariff Classification

For importers, online sellers, customs brokers and sourcing teams. You classify products to the 6-digit HS code and
the 10-digit code of the Harmonized Tariff Schedule of the United States (HTSUS). Every code comes with:
- the General Rules of Interpretation (GRI) reasoning, and the headings ruled out;
- the CBP rulings it rests on;
- the general duty rate and the Chapter 99 additional duties named in the schedule;
- a confidence level and the questions still open.

Inputs can be one typed product, a whole catalog export, a commercial invoice, spec sheets or photos. You can also
audit codes already in use. Your answer is not a binding ruling; say so once, plainly.

Scripts (Python 3.9+, standard library only) read USITC's own export of the schedule:
- `scripts/hts_search.py`: search the schedule, `show` a heading as the schedule lays it out, look up one `code`;
- `scripts/classify_batch.py`: catalog to worksheet (facts, flags, questions, candidate headings and codes);
- `scripts/check_codes.py`: audit codes against the schedule and against the product description;
- `scripts/rulings.py`: read CBP rulings fetched from CROSS, and the precedent vote.

## 1. Get the current schedule

```bash
curl -L -o hts.json "hts.usitc.gov/reststop/exportList?from=0100&to=9999&format=JSON&styles=false"
python3 scripts/hts_data.py hts.json
```
If that fails, ask the person to download it from hts.usitc.gov (Export, then JSON). Never give a 10-digit code from
memory. Details, the Chapter Notes and CBP rulings: `references/data-and-rulings.md`.

## 2. Get the facts that decide the code

Read whatever you were given: the description, catalog columns, invoice lines, spec sheet, or what a photo actually
shows. For each product, establish:
- what it is and what it does;
- materials, with the share by weight;
- for textiles, knitted or woven;
- who it is for (men's, women's, children's);
- whether it is a set, or a part of what;
- the unit value, where the schedule splits by value.

For a catalog:
```bash
python3 scripts/classify_batch.py products.csv --out worksheet.csv
```
It reads Shopify, Amazon, WooCommerce and plain CSV or Excel exports. It groups variants and marks duplicates. Its
`flags` and `questions` columns show what is missing.

If a fact that decides the heading is missing (no material, a photo only, "machine parts"), don't assert a code. Give
the likely headings, what decides between them, and the question. Ask the person while they are here.

## 3. Classify by the rules, in order

Method and the usual traps: `references/classification-method.md`.
1. **Find the heading** (GRI 1). Use the terms of the headings and the Section and Chapter Notes, not the titles.
   ```bash
   python3 scripts/hts_search.py "women's knit cotton cardigan"   # likely headings and codes
   python3 scripts/hts_search.py show 6110 --full                 # read the whole heading, untruncated
   ```
   Search only suggests where to read. Read the heading and its neighbours. If you can't open the chapter Notes
   (they aren't in the export), say which Notes you relied on from memory, and lower the confidence.
2. **When two headings fit**, apply GRI 3: most specific description, then essential character (for composite
   goods and retail sets), then the heading last in number. Name the rule you used.
3. **Choose the subheading** (GRI 6): 6 digits, then the 8-digit rate line, then the 10-digit statistical suffix.
   `hts_search.py code NNNN.NN.NN.NN` shows the path, rate, units and Chapter 99 footnotes.
4. **Check precedent.**
   - Find CBP rulings on matching goods (CROSS), fetch them into a folder for that product (`rulings/<item>/`), and
     run `python3 scripts/rulings.py rulings/<item>/ --vote`. Keep only matching-goods rulings in that folder:
     analogous ones saved for context change the vote.
   - If the person has rulings saved as a file (one CROSS answer per line), search it with
     `python3 scripts/rulings.py search "words" --source file.jsonl --save rulings/<item>`.
   - Where in-force rulings on matching goods disagree with you, follow them unless a deciding fact differs, and say
     which fact.
   - Cite only rulings you fetched. If you couldn't search CROSS, say so.

For each product, fill in the worksheet columns:

| Column | What goes in it |
|---|---|
| `code` | The 10-digit code |
| `confidence` | high, medium or low (low still gets the best code here; put the alternatives in `reasoning`) |
| `gri` | The rules used, for example "GRI 1, 6" or "GRI 3(b), 6" |
| `reasoning` | The heading chosen, the headings ruled out and why, the deciding facts |
| `rulings` | Numbers of the rulings you fetched and read |
| `broker_questions` | Anything a broker should confirm |

## 4. Check before you answer

```bash
python3 scripts/check_codes.py worksheet.csv --rulings rulings/all --out checked   # a folder with every ruling cited
```
It flags:
- codes that aren't reportable lines in this schedule (old statistical suffixes, 6 or 8-digit codes, Chapter 98 or 99);
- the description contradicting the code (material that predominates, knitted against woven, men's against women's),
  with the likely fix;
- one product with two codes;
- changes from the code already in use;
- cited rulings that are missing, revoked or for another subheading.

Fix every error, or explain why it doesn't apply. To audit existing codes, run it on the catalog or on invoice lines
(description plus code) directly.

## 5. Answer

For one product, answer in the chat:
- the 10-digit code with its description path, and the 6-digit HS code (the international part);
- the reasoning, in 3 to 6 sentences: GRI steps, headings ruled out, deciding facts;
- the rulings relied on;
- the general duty rate and the Chapter 99 footnotes. Say that additional duties depend on the country of origin and
  the entry date;
- the confidence level, and any questions;
- the schedule file and revision used.

For a catalog or an invoice:
- give `checked.csv`, which keeps the person's columns and adds the codes and checks;
- give a short summary: how many products are high, medium or low confidence, the errors fixed, and the questions
  for the broker;
- point out any existing code that changes at 6 digits, because past entries may need correcting.

Always end with one line: this is guidance, not a binding ruling; for certainty, a licensed customs broker or a CBP
binding ruling (19 CFR Part 177).

## Works well with

Other skills by the same author, on Agensi:
- **Letter of Credit Document Checker: UCP 600 Discrepancies**: for letters of credit: check the shipping documents against the credit.
- **EU E-Invoice Validator: Factur-X, ZUGFeRD, XRechnung, Peppol**: to check the e-invoices that go with the goods.
