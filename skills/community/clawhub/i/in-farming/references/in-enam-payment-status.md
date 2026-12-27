---
name: in-enam-payment-status
description: Check on eNAM that payment for a lot sold reached the farmer's bank and what to do if late (eNAM payment, paisa nahi aaya, mandi payment).
homepage: https://enam.gov.in/web/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2251543",
        "checked": "2026-12-19",
      },
  }
---

# eNAM sale payment status

## When to use

- "eNAM se bika maal ka paisa nahi aaya"
- "Check payment for my eNAM lot"
- "eNAM payment pending kitne din se hai"

## What you need

The farmer's eNAM login done by the user in the browser, the lot or trade date, the mandi and the commodity.

## Steps

1. Ask the user to open https://enam.gov.in/web/ in the OpenClaw browser and sign in themselves, typing any OTP or captcha.
2. Find the farmer's trade or sale history and locate the lot by date and mandi.
3. Read the sale amount, buyer payment status and the payment status to the farmer. Do not change anything.
4. If payment shows as paid, tell the user to check the bank passbook or SMS for the credit, and note that the account shown must match their registered account. Show only the last four digits of the account.
5. If it shows pending, tell the user to contact the mandi secretary or the eNAM mandi help desk listed on the site, with the lot number and date. Do not invent a helpline.
6. If the page is down, changed or has no history, say so and ask the user to retry later or send a screenshot.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep eNAM login details, full bank account or Aadhaar numbers. Do not store the session.

## Reply

Answer in the user's language. First line: paid or pending for the lot, with amount. Then the next action.

## Sources

https://enam.gov.in/web/
https://pib.gov.in/PressReleasePage.aspx?PRID=2251543
