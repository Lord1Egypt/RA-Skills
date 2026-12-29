---
name: amazon-order-history-export
description: Turn your Amazon order history download into Excel and CSV with every item and order, spending by month and year, refunds, your own categories and a budget-app import file, offline.
summary: "Amazon order history to Excel and CSV: turn Amazon's Request your data download into every item and order, spending by month and year, refunds, categories and a budget import file."
version: "1.0.1"
license: MIT
tags: ["finance", "personal", "small-business", "data", "file-conversion", "budgeting"]
keywords: ["amazon order history", "export amazon orders", "amazon order history report", "amazon purchase history csv", "amazon orders to excel", "how much have i spent on amazon", "amazon spending tracker", "retail.orderhistory", "amazon returns refunds", "ynab amazon import"]
use_cases:
  - "Export my Amazon order history to Excel"
  - "Work out how much I spent on Amazon each year"
  - "List my Amazon business purchases for taxes"
  - "Import my Amazon orders into YNAB or a budget sheet"
  - "Find my Amazon refunds and cancelled orders"
---

# Amazon order history to Excel and CSV

Amazon replaced its Order History Reports with a "Request your data" download: a zip of CSVs with one row per item,
cryptic columns and "Not Available" everywhere. This skill turns that (or an older Order History Report) into a
workbook people can use. Standard library only; nothing is uploaded and no Amazon login is needed.

- **Reads**: the download zip as it comes (`Retail.OrderHistory.1.csv` for Amazon.com, `.2` and on for other
  Amazon sites, zips inside zips), loose CSVs, older Order History Reports (Items), and refund or return CSVs.
  Columns are found by name; "Not Available" is treated as blank; `$1,234.56` and `12,99` both read.
- **Writes**: `amazon-orders.xlsx` (Items, Orders, By month, By year, Refunds, Tags), `amazon-items.csv`,
  `amazon-orders.csv` (one row per order with refunds and net), `spending-by-month.csv`, `spending-by-year.csv`,
  `budget-import.csv` (Date, Payee, Memo, Outflow, Inflow; works for YNAB and most budget apps; with several
  currencies, one file per currency instead: `budget-import-USD.csv`, `budget-import-EUR.csv`) and `report.md`.
  Money is written with 2 decimals.
- **Checks**: cancelled items are listed but kept out of spending; items repeated across overlapping downloads are
  counted once (two identical items in one file stay two); currencies are never added together; items without a
  total get one built from price, tax, shipping and discount, and the report says how many. Where several items
  share a shipment, Amazon's Shipment Item Subtotal and Tax are the shipment's, so an item without a total is built
  from unit price and unit tax x quantity instead (the report notes it). Digital orders (Kindle, apps, video) have
  different columns and are listed as not read.
- **Refunds** come from the refund/return payment CSVs and are matched per order (CustomerReturns files, which carry
  no amount, are ignored). They count in the year they were paid, so a refund in January for a December order lowers
  the new year's net, which can go negative.
- **Tags**: `--tag "Office=printer,ink,paper"` puts items in their own categories by whole words in the product name
  (any case, plurals too: "ink" matches "Inks" but not "Pink"), for business expenses, gifts, kids or hobbies.

## Steps

1. **Get the data.** If they don't have it, give the steps in `references/getting-your-data.md` (Request your data,
   category Your Orders). Ask for the whole zip.
2. **Run it.**
   `python scripts/amazon_orders.py "Your Orders.zip" --tz America/Chicago --out amazon`
   - Add `--tz America/Chicago` (their zone) as a rule: times in the download are UTC, so without it an evening
     order can land on the next day, month or year.
   - A year or a tax period: `--from 2026-01-01 --to 2026-12-31`.
   - One Amazon site: `--site amazon.co.uk`. Categories: `--tag "Name=word,word"` (repeat; first match wins).
3. **Read `report.md`** with them: totals by year and currency, biggest spends, cancelled items, rows counted once,
   built totals, and whether a refunds file was included.
4. Hand over the workbook or the CSV they need. For business expenses, `spending-by-tag.csv` and the Items sheet
   filtered by tag give the list with dates and order numbers.

## Rules

- Totals are Amazon's figures. A card statement shows charges per shipment, so its amounts can differ from order
  totals; say so before anyone reconciles one against the other.
- Tags are word matches, not tax categories. For tax deductions or business expenses, say that the person (or their
  accountant) decides what qualifies; the skill only sorts and totals.
- The download holds addresses and payment card types; don't copy them into anything shared. The outputs leave
  addresses out.

## Files

- `scripts/amazon_orders.py`: the command; totals, workbook, CSVs, report.
- `scripts/amazon_read.py`: finds the CSVs in zips and folders, maps columns, reads money and dates, removes repeats.
- `scripts/xlsx_out.py`: writes the Excel file (real numbers and dates).
- `references/getting-your-data.md`: requesting the download, what's in it, and its quirks.
- `examples/two_orders/`: an invented download file and what the command writes.

## Works well with

Other skills by the same author, on Agensi:
- **Bank Statement Converter: CSV, Excel, OFX, QIF, CAMT, MT940**: the card or bank side of the same spending.
- **Mileage Log for Taxes: IRS and HMRC from Timeline and GPX**: another self-employed record from your own data.
