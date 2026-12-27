---
name: in-berozgari-bhatta
description: Check status of Rajasthan youth allowance and unemployment schemes through SSO (berozgari bhatta, yuva sambal).
homepage: https://sso.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🎓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["youth"],
        "evidence": "https://sso.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan berozgari bhatta and youth schemes

## When to use

- "berozgari bhatta"
- "Berozgari bhatta ka status batao"
- "What youth schemes can I apply to in Rajasthan?"

## What you need

The user's SSO ID sign-in on their own machine and the scheme name if they know it. Ask for their date of birth and qualification only if the portal asks.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://sso.rajasthan.gov.in and have the user sign in with their SSO ID.
2. Find the youth allowance or the named scheme in the service list. Read the eligibility, documents and how to apply.
3. For status, open the application or status option and enter the application number the user gives. Read the stage and any payment or rejection note.
4. If the user wants to apply, go through the form as a guide: list the fields and documents, then fill from what the user gives and stop before submit.
5. If the scheme is not shown, closed, or the page has changed, say so and give the SSO link to check the current schemes.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of Aadhaar or bank account numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://sso.rajasthan.gov.in
