---
name: in-school-admission-rte
description: Explain RTE 25 percent quota admission: eligibility, documents and dates on the state portal (RTE admission, school lottery, EWS).
homepage: https://dsel.education.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🏫",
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
        "te"
      ],
      "users": [
        "parents",
        "low-income"
      ],
      "evidence": "https://udiseplus.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# RTE admission help

## When to use

- "RTE se admission kaise"
- "school lottery ka result kab aayega"
- "How do I apply under the RTE quota in my state?"

## What you need

The state, the child's age and class, and family income details. The user signs in themselves on the state portal.

## Steps

1. Open https://dsel.education.gov.in/ for the central information on the RTE Act. There is no API.
2. Find the user's state RTE portal link from that page or from the state's education department page. Use only the official link and say if you cannot find it.
3. Read the eligibility, documents and dates from the state page. Never state a date from memory.
4. If the user wants to fill the form, guide field by field and ask the user to sign in and enter OTP and captcha. Use the Approval step before any submit.
5. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
6. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep income certificate numbers.

## Reply

Answer in the user's language. First line: whether the child looks eligible as per the state page, and the dates. Then the documents and next action.

## Sources

https://dsel.education.gov.in/
https://udiseplus.gov.in/
