---
name: in-scholarship-find
description: Find scholarships by class, state, category and income and check deadlines on the National Scholarship Portal (NSP, scholarship, OTR, last date).
homepage: https://sje.rajasthan.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🎓",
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
        "en",
        "hi",
        "ta"
      ],
      "users": [
        "parents",
        "students",
        "scst-obc"
      ],
      "evidence": "https://scholarships.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# School scholarship finder

## When to use

- "bachche ki scholarship ke liye apply"
- "NSP last date kya hai"
- "Which scholarships can my daughter get after class 10?"

## What you need

Child's class, state, category (SC, ST, OBC or other), family income and type of school or college. The user signs in themselves; OTR (one time registration) is needed on the portal.

## Steps

1. Open https://scholarships.gov.in/ in the OpenClaw browser and find the scheme list or the page that shows schemes open for the user's profile.
2. Filter by class, state, category and income as the user told you. There is no public API; read the pages.
3. For each match read the eligibility, documents and the last date from the page. Never quote a date from memory.
4. For Rajasthan users, also check https://sje.rajasthan.gov.in for state schemes.
5. If the user wants to apply, ask them to sign in with OTR themselves and follow the Approval step before any submit. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
6. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep income certificate or caste certificate numbers.

## Reply

Answer in the user's language. First line: the schemes that fit. Then the last date for each as shown on the portal and the documents to keep ready.

## Sources

https://scholarships.gov.in/
https://sje.rajasthan.gov.in
