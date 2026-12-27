---
name: in-pan-api-verify
description: Explain why bulk or programmatic PAN verification needs a registered entity and what individuals can do instead (PAN verify API, KYC, Protean).
homepage: https://www.protean-tinpan.com
metadata:
  {
    "openclaw": { "emoji": "🏢" },
    "india":
      {
        "area": "identity-docs",
        "access": "guide",
        "languages": ["en"],
        "users": ["businesses"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Bulk PAN validation API

## When to use

- "PAN verify karo API se"
- "थोक में पैन सत्यापित करना है"
- "Is there an API to verify PAN numbers in bulk?"

## What you need

What the user wants to verify, for whom, and whether they are a registered entity. If they send a PAN card image, read it.

## Steps

1. Explain that PAN verification by API is not open to individuals. The catalog note says it needs a registered entity through NSDL (Protean) or the income tax department's KYC route. The Protean site is https://www.protean-tinpan.com; the user should check it for eligibility and process.
2. Ask whether the user is a registered business or intermediary. If yes, point them to the Protean site and the income tax site to check the application route; do not state fees or time limits.
3. If the user is an individual wanting to check their own PAN, point to the Income Tax e-filing portal and offer `in-pan-aadhaar-link-status` for link checks.
4. If the user sends a PAN card to read, extract the name, father's name, and date of birth, show only the last four characters of the number, and say that reading a card does not prove it is genuine.
5. You cannot verify a PAN and must not pretend to.

## Privacy

Never store full PAN numbers; show only the last four characters back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: 'Individuals cannot use the API; a registered entity can apply'. Then the next action.

## Sources

https://www.incometax.gov.in
https://www.protean-tinpan.com
