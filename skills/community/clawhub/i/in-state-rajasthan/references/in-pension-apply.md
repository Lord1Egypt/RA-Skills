---
name: in-pension-apply
description: Check eligibility and apply for Rajasthan social security pension (vidhwa, old age, disability pension, SSP, Mukhyamantri Samajik Suraksha)
homepage: https://ssp.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["disabled", "elders", "widows"],
        "evidence": "https://ssp.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Apply for Rajasthan social pension

## When to use

- "vidhwa pension kaise milegi?"
- "Mujhe budhape ki pension ke liye apply karna hai"
- "Am I eligible for disability pension in Rajasthan?"

## What you need

Which pension (old age, widow, disability or other), the applicant's name and district, and the user's own SSO or SSP login.
If the user has a rejection or pending notice, ask for a photo of it.

## Steps

1. Open https://ssp.rajasthan.gov.in in the OpenClaw browser.
2. Read the page for the pension the user named: eligibility conditions and the documents asked for. Tell the user the conditions as printed there; do not decide eligibility for them.
3. Ask the user to log in. If they have no account, point them to the registration link on that page.
4. For a status check, find the application status or search option and enter the application or Jan Aadhaar number the user gives you.
5. For a new application, fill the form from the user's answers, field by field, and stop on the review page.
6. If a document is rejected for size or format, tell the user the limit shown on the page.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: eligible as per the page, or the stage of the application. Then the documents still needed and the next step.

## Sources

https://ssp.rajasthan.gov.in
