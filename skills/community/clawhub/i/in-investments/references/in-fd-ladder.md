---
name: in-fd-ladder
description: Split bank deposits so each bank stays within the DICGC insurance cover, and build an FD ladder (DICGC, Rs 5 lakh limit, FD ladder, deposit insurance).
homepage: https://www.dicgc.org.in/
metadata:
  {
    "openclaw": {
      "emoji": "🪜",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders"
      ],
      "evidence": "https://www.dicgc.org.in/",
      "checked": "2026-12-19"
    }
  }
---

# FD ladder and DICGC limit

## When to use

- "5 lakh se zyada FD safe hai?"
- "Mere 12 lakh kaise baant kar rakhun?"
- "How do I spread deposits across banks for insurance?"

## What you need

Each deposit: bank, type (savings, FD), amount, and the date it matures. Also say if the account is joint or single.

## Steps

1. Ask for every deposit by bank, amount and maturity date.
2. Open https://www.dicgc.org.in/ and read the current cover and the rules for joint and other account types. The cover is per depositor per bank; the Rs 5 lakh limit comes from the catalog, so confirm it on the page.
3. Add up deposits per bank (principal plus interest earned). Mark any bank where the total is above the limit and show the excess amount.
4. Suggest a plain split: move the excess to another bank or keep it in other safe instruments. Do not name banks.
5. For a ladder, split the total into FDs that mature at different times, for example every few months, so some money is always free. Show a table.
6. On captcha, ask the user to type it. If the page is down or has changed, give the link and say to check by hand. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Say which banks are above the limit and by how much, then the proposed split.

## Sources

https://www.dicgc.org.in/
