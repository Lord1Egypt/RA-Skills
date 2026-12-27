---
name: in-cert-status
description: Track a certificate application (caste, income, domicile, EWS) on the state e-District portal with the user's login (certificate status, application status).
homepage: https://edistrict.up.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["applicants"],
        "evidence": "https://edistrict.up.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Track certificate application

## When to use

- "Certificate application status check karo"
- "मेरे प्रमाण पत्र का आवेदन कहाँ तक पहुँचा?"
- "Where is my income certificate application?"

## What you need

The user's state, the application or reference number, and the user's portal login. If the user has only the SMS or receipt, read the number from it.

## Steps

1. Ask which state and which certificate. The sample portal is https://edistrict.up.gov.in (UP); other states have their own e-District or service portal and there is no common API.
2. Open the portal in the OpenClaw browser (logged in as the user) and look for 'Track application', 'Application status' or similar. Names change, so read the page.
3. Enter the application or reference number and read the status, the date, and which officer or stage it sits at.
4. On a captcha or OTP, ask the user to enter it. If the page is down or looks different, give the portal link and ask the user to retry later or ask at the nearest common service centre.
5. If the status says rejected or returned, read out the reason shown. Do not reapply unless the user asks; then use the matching certificate skill.
6. If the certificate is ready, tell the user how the portal lets them download it; only download after the user says yes.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the status and date. Then the stage or reason, then the next action. If nothing is shown, say so and point to the portal.

## Sources

https://edistrict.up.gov.in
