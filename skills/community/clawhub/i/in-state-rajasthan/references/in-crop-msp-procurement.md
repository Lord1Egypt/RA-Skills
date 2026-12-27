---
name: in-crop-msp-procurement
description: Explain MSP procurement registration and status for moong, mustard and wheat in Rajasthan (MSP kharid, RAJFED, sarson, gehu).
homepage: https://sso.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://rajfed.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# MSP procurement registration

## When to use

- "MSP par sarson bechna hai"
- "MSP par sarson bechna hai, registration kaise hoga?"
- "Check my MSP procurement registration status."

## What you need

The crop, district, the user's SSO ID sign-in and the khasra details the form asks for. Ask for the crop if missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://rajfed.rajasthan.gov.in and find the current procurement notice for the crop. Read the registration dates and the rate as printed there; never state an MSP rate from memory.
2. If registration is on SSO, open https://sso.rajasthan.gov.in and have the user sign in with their SSO ID.
3. Go through the registration form as a guide: list the fields and documents, fill from what the user gives, and stop before submit.
4. For status, enter the registration number and read the stage and the purchase centre if shown.
5. If registration is closed, the page has changed or the site is down, say so and give the RAJFED link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of bank account and Aadhaar numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://rajfed.rajasthan.gov.in
https://sso.rajasthan.gov.in
