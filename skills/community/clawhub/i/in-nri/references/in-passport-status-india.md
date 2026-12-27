---
name: in-passport-status-india
description: Track an Indian passport application by file number and date of birth on Passport Seva (passport status, file number, passport kab aayega).
homepage: https://www.passportindia.gov.in/psp
metadata:
  {
    "openclaw": { "emoji": "🛂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi", "ta"],
        "users": ["everyone", "nris"],
        "evidence": "https://www.passportindia.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Track passport application status

## When to use

- "Track my passport status"
- "Mera passport kab aayega?"
- "Passport ka status batao, file number mere paas hai"

## What you need

The passport file number from the application receipt and the applicant's date of birth. If the user has no file number, ask them to send the receipt or the SMS from Passport Seva.

## Steps

1. Open https://www.passportindia.gov.in/psp in the OpenClaw browser. Older direct tracker links return 404, so start from this page and find the "Track Application Status" option.
2. Choose the file number option, then fill in the file number and date of birth exactly as on the receipt.
3. The page shows a captcha. Ask the user to type it, or send it in chat for this one use. Do not try to solve it yourself.
4. Read the status text and any date shown, and copy it as written. Do not guess a delivery date.
5. If the page is down or the status says "not found", ask the user to re-check the file number and try again later. There is no official open API, so do not use other sites.
6. If the status asks for a visit, police verification or a document, say what it asks and point to the Passport Seva page for the next action.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the file number or date of birth after the answer.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Start with the status line from the portal, then the next action (wait, visit, upload a document). Reply in the user's language.

## Sources

https://www.passportindia.gov.in/psp
https://www.passportindia.gov.in
