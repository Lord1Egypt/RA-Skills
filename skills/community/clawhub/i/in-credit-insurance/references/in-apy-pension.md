---
name: in-apy-pension
description: Check your Atal Pension Yojana (APY) contribution status and nominee through the official login (APY, NPS, PRAN, atal pension, pension yojana)
homepage: https://npscra.nsdl.co.in
metadata:
  {
    "openclaw": {
      "emoji": "👴",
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
        "workers",
        "women"
      ],
      "evidence": "https://www.pfrda.org.in",
      "checked": "2026-12-19"
    }
  }
---

# Check Atal Pension Yojana status

## When to use

- "APY me kitna jama hai?"
- "Check my APY contribution and nominee"
- The user forwards a document or message related to this task.

## What you need

The user's own login for https://npscra.nsdl.co.in, or the bank passbook or SMS that shows the APY debit.
The checked source says APY status is normally via the bank and could not confirm the NSDL page, so verify the page works before relying on it.

## Steps

1. Open https://npscra.nsdl.co.in in the OpenClaw browser and let the user log in themselves.
2. If the login page has no APY option or looks different, say so and tell the user to ask their bank branch or check https://www.pfrda.org.in for the current route.
3. Read, without changing anything: contribution amount, last contribution date, any missed contributions, pension amount chosen and the nominee name.
4. If a contribution is missed, say the bank account must hold the amount before the debit date and the user should check the exact penalty rule on the official page or with the bank.
5. On captcha or OTP, ask the user to type it. If the portal is down, ask them to retry later or visit their bank.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the last contribution date and status, then the nominee and the next action.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://npscra.nsdl.co.in
https://www.pfrda.org.in
