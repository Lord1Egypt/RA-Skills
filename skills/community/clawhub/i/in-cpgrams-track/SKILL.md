---
name: in-cpgrams-track
description: Check a CPGRAMS grievance status by registration number and explain who it is pending with (PG portal, DARPG, grievance status)
homepage: https://pgportal.gov.in/Status
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "pensioners", "salaried"],
        "evidence": "https://www.drishtiias.com/daily-updates/daily-news-analysis/centralised-public-grievance-redress-and-monitoring-system-cpgrams/print_manually",
        "checked": "2026-12-19",
      },
  }
---

# Track CPGRAMS status

## When to use

- "DARPG/E/2026/0012345 ka status batao"
- "Is my grievance closed?"
- "Meri shikayat kiske paas pending hai"

## What you need

The registration number, in the form shown on the receipt, such as DARPG/E/2026/0012345.
If missing, ask the user to find it in the SMS or e-mail from the portal.

## Steps

1. Open https://pgportal.gov.in/Status in the browser and enter the registration number.
2. The page shows a captcha. Ask the user to type it. Do not try to solve it.
3. Read: current status, the office it is pending with, dates, and any reply text.
4. Explain in plain words what the status means and the next step. If it is closed and the reply is unhelpful, offer `in-cpgrams-appeal`; the appeal status is at https://pgportal.gov.in/Appeal/Status.
5. If the number is not found, check the format with the user and try once more; then ask the user to check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://pgportal.gov.in/Status
https://pgportal.gov.in/Appeal/Status
