---
name: in-nps-open
description: Guide opening an NPS account for yourself or a child under NPS Vatsalya on the eNPS portal (open NPS, NPS Vatsalya, PRAN, eNPS).
homepage: https://enps.nsdl.com/eNPS/NationalPensionSystem.html
metadata:
  {
    "openclaw": { "emoji": "🏦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents"],
        "evidence": "https://www.pfrda.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# Open NPS or NPS Vatsalya

## When to use

- "bachche ke liye NPS Vatsalya"
- "Open an NPS account for me online"
- "NPS account kaise khole?"

## What you need

Whether the account is for the user or a child, and that the user is logged in on their own machine or ready to sign in.
The user must keep Aadhaar or PAN details, a bank account and a mobile number linked to Aadhaar ready, and type any OTP themselves.

## Steps

1. Open https://enps.nsdl.com/eNPS/NationalPensionSystem.html in the OpenClaw browser. That page could not be reached when checked on 2026-12-19, so tell the user it is unverified.
2. If the page does not load, say so and send the user to https://www.pfrda.org.in/ to find the current official registration route; do not guess another site.
3. Choose the registration type (individual or NPS Vatsalya for a minor) and read each form step to the user before filling it.
4. Fill only the details the user gives. For a child, ask for the parent or guardian details and the child's documents as the page lists them.
5. On captcha or OTP, stop and let the user type it. If the page layout has changed, describe what you see and ask the user, instead of guessing a field.
6. Before the final submit or the first payment, show the full summary and wait for yes. Note the PRAN or acknowledgement shown and tell the user to save it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank or nominee details after the form is done.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: where the process stands (not started, submitted, payment pending). Then the next step.

## Sources

https://enps.nsdl.com/eNPS/NationalPensionSystem.html
https://www.pfrda.org.in/
