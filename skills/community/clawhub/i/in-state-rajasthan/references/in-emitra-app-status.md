---
name: in-emitra-app-status
description: Check an e-Mitra or Rajasthan certificate application status from its receipt or application number (e-Mitra status, application status).
homepage: https://emitra.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm",
        "checked": "2026-12-19",
      },
  }
---

# e-Mitra application status

## When to use

- "meri e-Mitra application ka status batao"
- "Has my certificate application been approved?"

## What you need

The receipt or application number, and the user's SSO ID sign-in if the status page needs it. Ask for the number if missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://emitra.rajasthan.gov.in and find the application status or receipt search. If it needs login, open https://sso.rajasthan.gov.in and have the user sign in with their SSO ID.
2. Enter the receipt or application number and ask the user to type any captcha or OTP.
3. Read the service name, the date, and the current stage. If the page shows a remark or rejection reason, quote it.
4. Say the next action: wait, upload a missing document, or collect the certificate at the kiosk or download it on the portal.
5. If the number is not found, check for typing mistakes, then ask the user to ask at the kiosk where the application was made. If the site is down, try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of any application number or Aadhaar. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://emitra.rajasthan.gov.in
https://sso.rajasthan.gov.in
https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm
