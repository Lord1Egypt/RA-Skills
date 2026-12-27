---
name: in-kisan-registration-rajkisan
description: Apply for Rajasthan farmer subsidies on seeds, drip and tractor through the Raj Kisan portal (Raj Kisan Saathi, kisan yojana, anudan).
homepage: https://sso.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚜", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://rajkisan.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Raj Kisan scheme subsidies

## When to use

- "drip subsidy ke liye apply karna hai"
- "Which kisan yojana can I apply for?"
- "tractor anudan ka form kaise bharu"

## What you need

The scheme wanted, the farmer's Jan Aadhaar or SSO sign-in, and land details. Ask for what is missing.

## Steps

1. Open https://rajkisan.rajasthan.gov.in in the OpenClaw browser. For sign-in the user goes through https://sso.rajasthan.gov.in themselves. If a captcha or OTP appears, stop and ask the user to type it themselves.
2. Find the scheme under the portal's schemes or subsidies list and read its conditions, the documents and the last date the page shows.
3. Match the farmer's details to the conditions and list met, not met and unknown.
4. If the user wants to apply, fill only fields the user gave, using their profile data on the portal. Ask for anything missing; never guess land or bank details.
5. Read the full form back before submitting (see Approval). Note the application number after submission.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha.

## Reply

Answer in the user's language.
First line: which scheme fits and whether the farmer qualifies. Then the documents and the next action.

## Sources

https://rajkisan.rajasthan.gov.in
https://sso.rajasthan.gov.in
