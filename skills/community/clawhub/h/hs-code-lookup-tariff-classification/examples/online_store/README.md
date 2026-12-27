# Example: an online store's catalog (invented)

Brightwater Supply sells outdoor goods online. `products.csv` is its Shopify product export: 7 products, some
with size or color variants, 4 already carrying an HS code from the supplier.

```bash
python3 scripts/classify_batch.py examples/online_store/products.csv --out worksheet.csv
```

The worksheet groups the variants (one row per product) and flags:
- the picnic set as a retail set, asking which item gives it its essential character;
- the earbuds as electrical;
- the fleece pullover's missing men's or women's.

It also lists the usual headings and closest codes for each product. The classifier then filled in `code`,
`confidence`, `gri`, `reasoning` and `broker_questions` (`worksheet.csv` here).

```bash
python3 scripts/check_codes.py worksheet.csv --out checked
```

`checked.md` shows what changed:
- **The T-shirt** was coded 6109.90.10.07 (man-made fibers, 32%) but is 100% cotton: 6109.10.00.12, 16.5%.
  Past entries may have overpaid.
- **The insulated bottle** was coded as steel tableware (7323.93.00.80, 2%), but vacuum vessels have their own
  heading: 9617.00.10.00, 7.2%. Past entries may have underpaid, a question for the broker (prior disclosure).
- **The picnic set** has no code yet. Its essential character depends on what each item costs, so the question
  goes to the person.
- **The tote** comes from India, so the China-only Section 301 footnote on its line is marked as not applying.

The `rulings` column is empty because this example was made without access to CBP's ruling database. In a live run,
fetch the closest rulings into `rulings/` and run `check_codes.py worksheet.csv --rulings rulings/`.

Made with a USITC export of the schedule saved in June 2026. Rates and statistical suffixes change during the year,
so run it against the current export.
