---
name: in-senior-schemes-finder
description: Find central and state schemes for senior citizens by age, state and income on myScheme: pension, bus pass, health (senior citizen yojana, myScheme).
homepage: https://www.myscheme.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "family-elders",
      "access": "browser_login",
      "languages": [
        "hi",
        "en",
        "ta",
        "bn"
      ],
      "users": [
        "elders",
        "families"
      ],
      "evidence": "https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf",
      "checked": "2026-12-19"
    }
  }
---

# Senior citizen scheme finder

## When to use

- "buzurgon ke liye kaun si yojana hai"
- "What schemes can my 70 year old father get in Tamil Nadu?"
- "Vridh pension kaise milegi"

## What you need

Age, state, gender, category and rough income of the senior. No login is needed for the public search.

## Steps

1. Open https://www.myscheme.gov.in/ in the OpenClaw browser and use the find scheme or search feature.
2. Enter the age, state, gender, category and income the user gave. There is no individual API; use the page only.
3. For each result open it and read the benefit, eligibility, documents and how to apply, as shown.
4. List the best matches first. Never promise that the user qualifies; say the page shows the match and the office decides.
5. If the user wants to apply, follow the link on the scheme page and use the Approval step before any submit. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
6. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: how many schemes matched. Then each in one line, with the link and the next step.

## Sources

https://www.myscheme.gov.in/
