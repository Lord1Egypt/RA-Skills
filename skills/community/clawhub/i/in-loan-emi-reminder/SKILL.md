---
name: in-loan-emi-reminder
description: Build one list of all your EMIs, due dates and balances from SMS, statements and mandates and remind before due date (EMI, loan due date, ECS)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "⏰"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried",
        "shopkeepers"
      ],
      "evidence": "https://www.rbi.org.in",
      "checked": "2026-12-19"
    }
  }
---

# Track all my EMIs

## When to use

- "Mere sab EMI kab kab katte hai?"
- "List all my loan EMIs and due dates"
- "EMI bounce na ho, reminder laga do"

## What you need

Forwarded SMS or screenshots of loan debit alerts, loan statements, card statements and e-mandate details.
Ask which bank account the EMIs are paid from.

## Steps

1. Read each message or statement and extract: lender, loan type, EMI amount, debit date, remaining tenure or balance if shown, and the account or mandate used.
2. Merge duplicates. Build a table sorted by day of month with a monthly total.
3. Flag EMIs that fall on the same days and compare with the user's salary date if the user gives it. Warn if the account balance is likely to be short.
4. Note any bounce or late fee messages and which loan they refer to.
5. Offer a reminder two days before each due date. Create reminders only after the user says yes.
6. If data is missing, ask for the lender's statement; do not guess.
7. Remind the user that bounced EMIs and missed payments can lower the credit score, and offer `in-improve-credit-score`.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not keep the document after answering unless the user asks.
Keep only the lender name, EMI amount and due day if the user agrees to reminders.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://www.rbi.org.in
