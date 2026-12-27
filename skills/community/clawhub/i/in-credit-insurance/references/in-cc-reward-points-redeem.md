---
name: in-cc-reward-points-redeem
description: Check credit card reward points balance and expiry from your bank login or statement, and list redemption options (reward points expire, redeem points)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "🎁",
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
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://www.rbi.org.in",
      "checked": "2026-12-19"
    }
  }
---

# Check and use reward points

## When to use

- "mere reward points kab expire honge?"
- "Mere reward points kab expire honge?"
- "How many reward points do I have and how to use them?"
- The user forwards a document or message related to this task.

## What you need

The user's own login to their bank's net banking or card app on this machine, or the statement PDF that shows points.
The bank site is not fixed; ask the user for their bank's official site.

## Steps

1. If the user sends a statement, read the points opening balance, earned, redeemed and closing balance, and any expiry note.
2. Otherwise open the bank's official card or net banking page in the OpenClaw browser and let the user log in themselves.
3. Read the reward section: balance, expiry dates and the redemption catalogue.
4. List options such as statement credit, vouchers or air miles with the point value shown on the page; do not state values from memory.
5. On captcha, OTP, outage or a changed page, ask the user to complete it or send a screenshot of the points page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with points balance and the nearest expiry date, then the best-value option shown on the page.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in
