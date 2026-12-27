---
name: in-scholarship-status
description: Check a National Scholarship Portal application, verification and DBT payment status (NSP status, scholarship paise nahi aaye, DBT).
homepage: https://scholarships.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📋",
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
        "en"
      ],
      "users": [
        "parents",
        "students"
      ],
      "evidence": "https://scholarships.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Scholarship status check

## When to use

- "scholarship paise nahi aaye"
- "Check my NSP application status"
- "Is my scholarship verified by the institute?"

## What you need

The user must sign in on the NSP themselves. Ask for the application ID if the portal needs it.

## Steps

1. Open https://scholarships.gov.in/ in the OpenClaw browser and ask the user to sign in. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
2. Open the page for application status and read: application ID, scheme, status at each level (institute, state or district, ministry) and any payment status.
3. If the status is pending or rejected, read the reason shown and tell the user which office has to act. Do not edit the application without the user saying so.
4. If the status says paid but money has not arrived, tell the user to check the bank account that is seeded to Aadhaar for DBT and ask the bank.
5. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the status and where it is stuck. Then the next action and who to contact.

## Sources

https://scholarships.gov.in/
