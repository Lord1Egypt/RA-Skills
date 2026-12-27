---
name: in-insurance-complaint
description: Draft an insurance claim rejection complaint to the insurer, IRDAI Bima Bharosa and the Insurance Ombudsman (health claim rejected, LIC maturity)
homepage: https://bimabharosa.irdai.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "☂️",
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
        "elders",
        "families",
        "salaried"
      ],
      "evidence": "https://irdai.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Insurance claim rejection complaint

## When to use

- "Health claim reject hua, kya karun"
- "LIC maturity ka paisa nahi aaya"
- "Complain about my rejected insurance claim"

## What you need

The policy number, insurer name, claim number, the rejection or delay letter, dates and the documents sent. For the portal, the user's login.

## Steps

1. Read the rejection or delay letter. Note the insurer, policy number, claim number, reason given and the date.
2. Step 1: draft a written complaint to the insurer's grievance officer with the facts and the relief asked. Show it before it is sent.
3. Step 2: if there is no reply or the answer is unsatisfactory, register on the IRDAI Bima Bharosa portal https://bimabharosa.irdai.gov.in/ (login). Ask the user to log in themselves.
4. Step 3: for further escalation, the Insurance Ombudsman at https://www.cioins.co.in/ . Tell the user to check that page for the eligibility and the time limit.
5. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
6. Read out any complaint number shown and offer `in-deadline-reminder`.
7. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the next step and where. Then the draft. This is not legal advice.

## Sources

https://bimabharosa.irdai.gov.in/
https://www.cioins.co.in/
https://irdai.gov.in/
