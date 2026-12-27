---
name: in-pmkisan-installment-date
description: Tell the latest released PM-KISAN instalment and the expected next release from the official page and PIB (agli kist kab aayegi, 2000 rupaye).
homepage: https://pib.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗓️" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://pmkisan.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Next PM-KISAN instalment date

## When to use

- "agli kist kab aayegi"
- "When is the next PM-KISAN instalment?"
- "PM Kisan ki 23vi kist kab aayi"

## What you need

Nothing needed. If the user wants to know if their own payment arrived, use `in-pmkisan-status`.

## Steps

1. Open https://pmkisan.gov.in/ with web_fetch and read the home page notice for the latest released instalment and its date.
2. Check the PIB press releases at https://pib.gov.in for the release announcement and quote its date.
3. For the next instalment, say the official date only if announced. Otherwise say it is not announced and that past releases came about every four months; label it as a past pattern, not a promise.
4. Remind the user that a payment needs eKYC, bank seeding and land seeding to be done; offer `in-pmkisan-ekyc` and `in-pmkisan-status`.
5. If the site is down or has not changed, say so and link it.

## Privacy

Nothing personal is kept.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the latest instalment and date first, then the next date or that it is not announced, then the offer to check the user's status.
Answer in the user's language.

## Sources

https://pmkisan.gov.in/
https://pib.gov.in
