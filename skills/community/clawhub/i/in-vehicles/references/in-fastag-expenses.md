---
name: in-fastag-expenses
description: Summarise toll spend from FASTag statements or bank SMS for reimbursement claims (FASTag statement, toll kharcha, expense report, cab driver).
homepage: https://fastag.ihmcl.com
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["cab-drivers", "salaried"],
        "evidence": "https://fastag.ihmcl.com",
        "checked": "2026-12-19",
      },
  }
---

# FASTag spend report

## When to use

- "is mahine ka toll kharcha"
- ""Total toll spend for the month from this statement""

## What you need

The FASTag statement PDF from the issuer, a bank statement, or forwarded toll SMS messages for the period. Ask for the month or date range.

## Steps

1. Read the document or message the user sends; if it is unreadable, ask for a clearer photo or the PDF.
2. Pull each toll entry: date, time, toll plaza, amount, and vehicle number. Ignore recharge and wallet top-up lines.
3. Group the tolls by day or trip if the user asks, and add up the total. Show the sum with the count of entries.
4. Flag any entry that looks doubled (same plaza within minutes) and offer `in-fastag-wrong-deduction`.
5. Offer a plain table the user can paste into a reimbursement form. Do not file anything.

## Privacy

Keep only totals if the user wants a record; drop the vehicle number and tag ID. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: total toll spend for the period and number of tolls. Then the table and any flagged entries.

## Sources

https://fastag.ihmcl.com
