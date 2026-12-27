---
name: in-cghs-esi-claim
description: Check ESIC insurance and medical benefit status after login, and explain how to get treatment or file a claim (ESI, ESIC, ESI card, medical benefit)
homepage: https://www.esic.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🩺",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "credit-insurance",
      "access": "browser_login",
      "languages": [
        "hi"
      ],
      "users": [
        "workers"
      ],
      "evidence": "https://www.esic.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# ESI benefits check

## When to use

- "ESI me ilaaj kaise milega?"
- "How do I get treatment under ESIC?"
- The user forwards a document or message related to this task.

## What you need

The user's own login on https://www.esic.gov.in (insured person login) or their ESI number from the pay slip.
Ask which benefit: medical, sickness, maternity or disablement.

## Steps

1. Open https://www.esic.gov.in in the OpenClaw browser; let the user log in and type the captcha or OTP themselves.
2. Read, without changing anything: whether the insurance number is active, contribution status, dispensary or hospital allotted and family members listed.
3. Explain the benefit the user asked about using the ESIC pages; do not quote limits or rates from memory.
4. If the user's contribution or card status looks wrong, tell them to raise it with their employer and the nearest ESIC branch office listed on the site.
5. The title mentions CGHS; CGHS is a separate scheme for central government staff and this skill does not cover it; tell the user to check the official CGHS page.
6. If the site is down or the layout changed, link https://www.esic.gov.in and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with active or inactive status and the allotted facility, then the next step for the benefit asked.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.esic.gov.in
