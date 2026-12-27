---
name: in-ration-card-status-2
description: Check Karnataka ration card BPL, APL or AAY application, correction and member add status on Ahara (ration card status, paddita card, Ahara).
homepage: https://ahara.karnataka.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "📋",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "poor households",
        "women"
      ],
      "evidence": "https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/",
      "checked": "2026-12-19"
    }
  }
---

# Ration card application status

## When to use

- "ration card status"
- "paddita card arji yenaayitu"
- "Ration card status nodi"
- "Paddita card arji yenaayitu?"

## What you need

The application number or the ration card number, and the district. The user types any captcha themselves.

## Steps

1. Open https://ahara.karnataka.gov.in and find the status lookup forms for your region. There is no API; the forms use a captcha. If the page is down or changed, say so and ask the user to retry later.
2. Pick the right form: new application, correction or member add.
3. Enter the number the user gave. Show it back and wait for the user to confirm.
4. Stop at the captcha and let the user type it.
5. Read the status: stage, date and any remark or rejection reason. Explain it in plain words.
6. If the application is pending a long time, tell the user to contact the local food office with the application number.
7. If no record is found, check the number and the district with the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep full card or Aadhaar numbers; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: the status and date, then the next action.

## Sources

https://ahara.karnataka.gov.in
https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/
