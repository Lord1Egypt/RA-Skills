---
name: in-discom-bill-pay-status
description: Look up a Rajasthan bijli bill by K number and guide the payment on the discom site (bijli bill payment, K number, JVVNL).
homepage: https://energy.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://jvvnl.org",
        "checked": "2026-12-19",
      },
  }
---

# Bijli bill amount and payment

## When to use

- "K number se bill"
- "K number se bill dekho"
- "Bijli bill kitna baaki hai?"

## What you need

The K number and the discom (JVVNL, AVVNL or JdVVNL). If unsure of the discom, ask the district.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://jvvnl.org (or the user's discom site linked from https://energy.rajasthan.gov.in) and find the bill view or pay bill option.
2. Enter the K number and ask the user to type any captcha.
3. Read the bill month, amount, due date and any arrears shown.
4. If the user wants to pay, stop before the payment page and show the amount and the K number's last four digits. The user pays themselves; never enter a UPI or card PIN.
5. Ask the user to save the receipt from the site after payment.
6. If the site is down or the number is not found, ask the user to check the number on the bill and try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of the K number; do not keep card or UPI details. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://jvvnl.org
https://energy.rajasthan.gov.in
