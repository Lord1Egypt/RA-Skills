---
name: in-land-encumbrance-check
description: Get or read an encumbrance certificate (EC) showing loans, mortgages or litigation on a property (EC, encumbrance certificate, nagaral, loan check).
homepage: https://tnreginet.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔐", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "kn", "ml", "ta", "te"],
        "users": ["borrowers", "buyers", "loan-applicants"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# Encumbrance certificate

## When to use

- "EC nikalna hai Chennai plot ka"
- "Get encumbrance certificate for my flat in Hyderabad"
- "Encumbrance certificate mein kya hota hai?"

## What you need

State, sub-registrar office, survey or document number, the period to search, and the user's login on the state portal.

## Steps

1. Choose the portal: Tamil Nadu https://tnreginet.gov.in, Telangana https://registration.telangana.gov.in, Karnataka https://kaverionline.karnataka.gov.in. For other states ask the user for the official link; do not guess.
2. Ask the user to log in. Open the encumbrance certificate service and enter the district, office, property details and the period of years.
3. Read the fee shown and tell the user; payment is done by the user on the portal.
4. When the certificate comes, read each entry: date, document type (sale, mortgage, release), parties.
5. Say "nil" means no registered transaction in that period, and that an unregistered claim will not show.
6. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: nil or the number of entries found. Then any mortgage or open loan entry and the next action.

## Sources

https://tnreginet.gov.in/portal/
https://registration.telangana.gov.in
https://kaverionline.karnataka.gov.in
