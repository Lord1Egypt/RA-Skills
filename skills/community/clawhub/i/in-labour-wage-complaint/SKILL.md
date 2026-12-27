---
name: in-labour-wage-complaint
description: Draft a complaint for unpaid wages or PF and ESI issues to the labour commissioner or EPFiGMS (tankhwah nahi mili, PF, gig worker)
homepage: https://shramsuvidha.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "👷",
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
        "workers",
        "migrants",
        "gig"
      ],
      "evidence": "https://epfigms.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Unpaid wages and labour complaint

## When to use

- "Malik ne tankhwah nahi di"
- "Meri PF nahi kat rahi, complaint karni hai"
- "Employer has not paid my salary for 3 months"

## What you need

The employer's name and address, the user's joining date, wages due and months, any appointment letter, payslip, bank entries or chats, and for PF the UAN and the PF office.

## Steps

1. Ask the issue: unpaid wages, PF not deposited, ESI not given, or other. Collect employer details, dates, and what is due.
2. Check proof: appointment letter, payslips, bank statement, attendance, messages. If proof is missing, note that and continue.
3. For PF complaints, open https://epfigms.gov.in/ in the browser and use the grievance registration. Ask the user to enter OTP or captcha themselves.
4. For wages and other labour issues, the Shram Suvidha site https://shramsuvidha.gov.in/ and the state labour department portal are the places to check; tell the user to confirm the right office for their state.
5. Draft the complaint with the employer, dates, amounts due and the relief asked. Show it before it is submitted.
6. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
7. Read out the grievance number shown and offer `in-deadline-reminder`.
8. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: where the complaint goes. Then the draft or the number and the next step. This is not legal advice.

## Sources

https://shramsuvidha.gov.in/
https://epfigms.gov.in/
