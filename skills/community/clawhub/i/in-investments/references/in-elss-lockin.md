---
name: in-elss-lockin
description: Work out when each ELSS mutual fund investment unlocks after its 3-year lock-in, from your CAS (ELSS, lock-in, tax saving fund, 80C, SIP).
homepage: https://www.incometax.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🔒"
    },
    "india": {
      "area": "investments",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://www.amfiindia.com/",
      "checked": "2026-12-19"
    }
  }
---

# ELSS lock-in tracker

## When to use

- "ELSS kab nikal sakta hun"
- "Meri ELSS SIP ka kaunsa installment free hai?"
- "When does each ELSS lot unlock?"

## What you need

A CAMS or KFintech CAS or the scheme statement showing each purchase date for the ELSS scheme.

## Steps

1. Read the statement and find the ELSS scheme. List each purchase: date, amount and units.
2. Each purchase has its own lock-in of three years from its own date. For a SIP, each instalment unlocks on its own date.
3. Compute the unlock date for each lot as purchase date plus three years. Mark each lot as locked or free as of today.
4. Show the total units free now and the next unlock dates.
5. Do not give tax advice. For tax effects on redemption, point to https://www.incometax.gov.in/ or a chartered accountant. For exit rules see `in-exit-load-check`.
6. If the statement does not show all purchase dates, ask the user for the full statement.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Say how many units are free today, then the next unlock dates in a short list.

## Sources

https://www.amfiindia.com/
