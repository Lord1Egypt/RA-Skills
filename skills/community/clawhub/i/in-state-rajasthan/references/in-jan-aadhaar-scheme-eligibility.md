---
name: in-jan-aadhaar-scheme-eligibility
description: List welfare schemes a family gets or may be eligible for under Rajasthan Jan Aadhaar (Jan Aadhaar yojana, parivar, scheme list).
homepage: https://janaadhaar.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "👪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families", "low-literacy-users"],
        "evidence": "https://janaadhaar.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Schemes linked to Jan Aadhaar

## When to use

- "mere parivar ko kaun si yojana mil sakti hai"
- "Which schemes is my family eligible for?"
- "Jan Aadhaar se kaun kaun si yojana chal rahi hai"

## What you need

The Jan Aadhaar number or enrolment number and the registered mobile for the OTP. Ask if missing.

## Steps

1. Open https://janaadhaar.rajasthan.gov.in in the OpenClaw browser; the user signs in themselves. If a captcha or OTP appears, stop and ask the user to type it themselves.
2. Open the Jan Aadhaar Yojana dashboard after login. Read the schemes shown as already benefiting and those listed as eligible.
3. List each scheme with the member and status. Do not add schemes the dashboard does not show.
4. For a scheme the user wants, say where to apply from the portal page and offer the matching skill if there is one.
5. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
6. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha.

## Reply

Answer in the user's language.
First line: how many schemes the family benefits from. Then each scheme in one short line and the next action.

## Sources

https://janaadhaar.rajasthan.gov.in
