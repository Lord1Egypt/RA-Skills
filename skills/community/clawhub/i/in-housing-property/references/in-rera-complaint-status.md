---
name: in-rera-complaint-status
description: Check status and next hearing date of a RERA complaint on the state RERA portal (RERA complaint status, hearing date, order)
homepage: https://maharera.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["buyers"],
        "evidence": "https://www.freepressjournal.in/mumbai/maharera-relief-to-homebuyers-resolves-5267-complaints-between-october-2024-july-2025",
        "checked": "2026-12-19",
      },
  }
---

# Track RERA complaint or hearing

## When to use

- "meri RERA complaint ka status"
- "When is my RERA hearing?"
- "Complaint number se RERA order dekh do"

## What you need

The state, the complaint number, and the user logged in on the state RERA portal in the OpenClaw browser. If the user does not know the complaint number, ask for the acknowledgement or email.

## Steps

1. Open the state RERA portal. For Maharashtra use https://maharera.maharashtra.gov.in; for other states ask for the official RERA site.
2. Go to the complaint status or hearing section and search by complaint number. Page names differ by state, so read the menu rather than assume.
3. Read the status, the date and bench of the next hearing, and any order or uploaded document.
4. If a captcha or OTP appears, ask the user to complete it. If the site is down or the layout changed, say so and give the portal link. There is no open API, so do not look elsewhere.
5. Read only; do not submit anything or upload documents.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language. First line: status and next hearing date. Then the order summary, if any, and what to prepare.

## Sources

https://maharera.maharashtra.gov.in
https://www.freepressjournal.in/mumbai/maharera-relief-to-homebuyers-resolves-5267-complaints-between-october-2024-july-2025
