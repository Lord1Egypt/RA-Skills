---
name: in-welfare-mahadbt-scholarship
description: Track a MahaDBT scholarship application and fix Aadhaar bank-seeding problems (MahaDBT, scholarship status, DBT, Maharashtra).
homepage: https://mahadbtmahait.gov.in
metadata:
  {
    "openclaw": { "emoji": "🎓",
    "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["students"],
        "evidence": "https://mahadbtmahait.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# MahaDBT scholarship status

## When to use

- "scholarship ala nahi"
- "MahaDBT status"
- "Mera MahaDBT scholarship abhi tak kyun nahi aayi?"

## What you need

The user's MahaDBT login (Aadhaar OTP) on their own machine, and the scholarship name or application ID if they have it.
If the user has no application yet, say so and point to the portal.

## Steps

1. Open https://mahadbtmahait.gov.in in the OpenClaw browser and choose the applicant login.
   The portal may block automated or non-Indian access; if it returns an error or times out, tell the user and ask them to try later.
2. Ask the user to enter their Aadhaar number and the OTP themselves. Do not type or guess the OTP.
3. After login, open the applied schemes or application status section. Read for each application: scheme name, application status, and any remark or objection.
4. If the status says the application is pending, returned or rejected, read the remark and explain it in plain words.
5. For a payment that has not arrived, check the remark for Aadhaar or bank-account problems.
   If it mentions Aadhaar seeding, explain that the bank account must be linked to the user's Aadhaar and enabled for DBT, and tell the user to ask their bank branch to do this.
   Do not promise a payment date.
6. If the portal layout has changed and a section is not found, describe what is visible and link the official page. Do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full Aadhaar number, bank account number or OTP. Show only the last four digits back.

## Reply

Reply in the user's language (Marathi, Hindi or English).
First line: the application status. Then the remark or reason, then the next action, for example the Aadhaar-seeding fix at the bank.

## Sources

https://mahadbtmahait.gov.in
