---
name: in-edaakhil-track
description: Track consumer case hearing dates, orders and set reminders on e-Jagriti (e-Daakhil, consumer court, next date, order download)
homepage: https://e-jagriti.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📅",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "civic-complaints",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "consumers"
      ],
      "evidence": "https://www.tribuneindia.com/news/india/1-50-lakh-consumer-grievances-out-of-1-62-lakh-cases-disposed-of-via-e-jagriti-portal-in-2025-mos/",
      "checked": "2026-12-19"
    }
  }
---

# Track consumer case hearings

## When to use

- "Meri consumer case ki next date kya hai"
- "Consumer case order download karna hai"
- "Track my e-Jagriti case"

## What you need

The user's e-Jagriti login and the case or diary number.

## Steps

1. Open https://e-jagriti.gov.in/ in the browser and ask the user to log in themselves.
2. Go to the case status section and search by the case or diary number.
3. Read: case stage, next hearing date, commission, and the list of orders or notices.
4. If the user wants an order, open the order listing and download it only if the site offers it. Summarise what the order says in plain words and flag any date by which the user must act.
5. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
6. Offer a reminder before the next date using the calendar, only after the user says yes.
7. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the next date and commission. Then the latest order in one or two lines and the action due.

## Sources

https://e-jagriti.gov.in/
https://www.tribuneindia.com/news/india/1-50-lakh-consumer-grievances-out-of-1-62-lakh-cases-disposed-of-via-e-jagriti-portal-in-2025-mos/
