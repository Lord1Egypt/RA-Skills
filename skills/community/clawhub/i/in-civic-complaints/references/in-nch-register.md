---
name: in-nch-register
description: Draft and lodge a National Consumer Helpline complaint against a company on the portal, WhatsApp or 1915 (NCH, INGRAM, refund, consumer complaint)
homepage: https://consumerhelpline.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📞",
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
        "en",
        "ta",
        "bn"
      ],
      "users": [
        "consumers",
        "gig",
        "salaried",
        "students"
      ],
      "evidence": "https://www.freepressjournal.in/business/national-consumer-helpline-receives-one-lakh-complaints-per-month-hike-in-grievance-registration-through-whatsapp",
      "checked": "2026-12-19"
    }
  }
---

# File a National Consumer Helpline complaint

## When to use

- "Amazon pe refund nahi mila, NCH me complaint karo"
- "Flight refund ki shikayat"
- "Register a complaint on the consumer helpline"

## What you need

The company name, the order or booking details, bills and screenshots, dates of earlier contact, the relief asked, and the user's NCH login.

## Steps

1. Collect facts: company, product or service, amount, dates, what happened, earlier complaint numbers and replies. Ask for any missing proof.
2. Pick the sector the portal lists for the company, for example e-commerce, airlines or banking.
3. Draft the complaint text and show it to the user.
4. Open https://consumerhelpline.gov.in/ (the INGRAM portal) in the browser and ask the user to log in themselves.
5. Choose the sector and company, enter the details and paste the text, then attach the proofs.
6. Alternative routes: WhatsApp 88000 01915 (you draft the text, the user sends it from their own WhatsApp) and the call number 1915.
7. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
8. Read out the docket number and offer `in-deadline-reminder` for the follow-up; if unresolved, use `in-edaakhil-file`.
9. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: complaint lodged with docket number, or what is missing. Then what to expect and the next step.

## Sources

https://consumerhelpline.gov.in/
https://www.freepressjournal.in/business/national-consumer-helpline-receives-one-lakh-complaints-per-month-hike-in-grievance-registration-through-whatsapp
