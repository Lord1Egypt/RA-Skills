---
name: in-land-dispute-case-status
description: Check status and next hearing date of a civil or revenue court case on a land dispute using the CNR number on eCourts (CNR, case status, next date).
homepage: https://services.ecourts.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏛️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "landowners"],
        "evidence": "https://services.ecourts.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Land dispute court case status

## When to use

- "Zameen ke case ki next date kya hai"
- "Check my court case status, CNR attached"
- "Case ka status dekho"

## What you need

The 16-character CNR number, or the case type, number, year and court. The captcha will need the user.

## Steps

1. Open https://services.ecourts.gov.in in the OpenClaw browser and go to Case Status, then Search by CNR Number.
2. Enter the CNR number the user gave.
3. Ask the user to type the captcha, or to send it in chat for this one use.
4. Read: case title, court, case stage, next hearing date, last order date and the last order text.
5. If the search by CNR fails, try case type, number and year with the court name. There is no official open API for individuals; the eCourts mobile app also works.
6. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: next hearing date and the court. Then the stage and the last order in a sentence. Say the court record is what counts.

## Sources

https://services.ecourts.gov.in
