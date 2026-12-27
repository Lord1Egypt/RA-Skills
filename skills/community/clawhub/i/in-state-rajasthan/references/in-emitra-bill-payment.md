---
name: in-emitra-bill-payment
description: Guide paying electricity, water, challan and fee dues through e-Mitra and keep the receipts (e-Mitra bill payment, bijli bill e-Mitra).
homepage: https://emitra.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["rural", "shopkeepers"],
        "evidence": "https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm",
        "checked": "2026-12-19",
      },
  }
---

# Pay bills through e-Mitra

## When to use

- "bijli bill e-Mitra se kaise bhare"
- "How do I pay a challan through e-Mitra?"

## What you need

The kind of bill, the account or K number, and the user's e-Mitra or SSO sign-in. Ask for what is missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://emitra.rajasthan.gov.in and have the user sign in; if it uses SSO, the user signs in at https://sso.rajasthan.gov.in themselves.
2. Find the bill or fee payment option for the kind of dues. Read the services and fees shown on the page; do not quote a charge from memory.
3. Enter the account number, fetch the amount and show it to the user.
4. Stop before the payment page. The user pays themselves; never enter a payment PIN or UPI PIN.
5. Tell the user to download or save the receipt, and note its number. If payment fails or is debited without a receipt, ask them to keep the transaction message and ask at the kiosk or the portal's help page.
6. If the site is down or has changed, give the link and ask them to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of account numbers; do not keep payment details. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://emitra.rajasthan.gov.in
https://sso.rajasthan.gov.in
https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm
