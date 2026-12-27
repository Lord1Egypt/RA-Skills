---
name: in-edistrict-application-status
description: Track a Kerala e-District certificate application by application number and explain delays or rejection (income certificate status)
homepage: https://edistrict.kerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "🔎", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["parents", "salaried", "students"],
        "evidence": "https://edistrict.kerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Track e-District application status

## When to use

- "Ente income certificate status enthaayi?"
- "e-district application status check"
- "എന്റെ ഇ-ഡിസ്ട്രിക്ട് അപേക്ഷയുടെ സ്ഥിതി അറിയണം"

## What you need

The application number, and the applicant's mobile if the page asks. A photo of the acknowledgement slip works.

## Steps

1. If the user sent an acknowledgement slip or SMS, read the application number from it.
2. Open https://edistrict.kerala.gov.in in the OpenClaw browser and go to Track Application. Enter the application number. No API exists, so read the page.
3. Read: service name, date submitted, current stage (for example with village officer or sent back), and any remark.
4. If it was returned or rejected, quote the reason shown and list what the user must fix. Explain that the user can reapply or visit the village office.
5. If the application is pending, say who holds it as shown. Do not guess the time left; suggest asking the village office or Akshaya centre.
6. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the application number if the user agrees; do not keep Aadhaar or mobile numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: status and stage. Then the remark or reason, then the next action.

## Sources

https://edistrict.kerala.gov.in
