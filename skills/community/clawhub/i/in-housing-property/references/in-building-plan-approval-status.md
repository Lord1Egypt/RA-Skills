---
name: in-building-plan-approval-status
description: Check building plan or completion certificate status on a municipal e-permit portal (naksha pass, building permit, completion certificate, OC).
homepage: https://www.india.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏗️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["builders", "homeowners"],
        "evidence": "https://www.india.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Building plan approval status

## When to use

- "Naksha pass kab hoga"
- "Check my building plan approval status"
- "Completion certificate mila ya nahi?"

## What you need

The city or municipal body, the application or file number, and the user's login on that body's e-building permit portal. Ask for the portal link; each city has its own and there is no common API.

## Steps

1. Ask the user for the official e-building permit portal link of their municipal body, or find it from the National Portal at https://www.india.gov.in. Do not guess a link.
2. Ask the user to log in. Open the application tracking page and enter the file number.
3. Read the current stage (submitted, scrutiny, objection, approved, rejected), the officer or department it sits with, and any objection listed.
4. If an objection is listed, read it out and say what document or correction is asked for.
5. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: current stage and date. Then any objection and what to submit. End with the portal link.

## Sources

https://www.india.gov.in
