---
name: in-kseb-bill-due-reminder
description: Find your KSEB bill due date, remind you to pay and give the official payment link (KSEB bill, current bill, quick pay, e-NACH).
homepage: https://wss.kseb.in
metadata:
  {
    "openclaw": {
      "emoji": "💡",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-kerala",
      "access": "browser_login",
      "languages": [
        "ml",
        "en"
      ],
      "users": [
        "households",
        "shopkeepers"
      ],
      "evidence": "https://apps.apple.com/us/app/kseb/id6480101275",
      "checked": "2026-12-19"
    }
  }
---

# KSEB bill due date and payment link

## When to use

- "KSEB bill adakkanulla date"
- "remind me to pay current bill"
- "കറന്റ് ബിൽ അടയ്ക്കാനുള്ള അവസാന തീയതി എന്ത്"
- "KSEB ka bill kab tak bharna hai, yaad dila dena"

## What you need

The consumer number, or the bill as a photo, PDF or SMS.
The user pays themselves; you never pay.

## Steps

1. If the user sends a bill or SMS, read the consumer number, amount and due date from it.
2. Otherwise open https://wss.kseb.in in the OpenClaw browser. The KSEB app lists quick pay without registration, so tell the user they can use it. Ask the user to log in or enter the consumer number and any captcha themselves.
3. Read the current bill amount and due date from the page. If the site is down, say so and use the bill the user has.
4. Offer a reminder two days before the due date. Create it only after the user says yes.
5. Give the official payment page https://wss.kseb.in and mention the KSEB app, which lists quick pay, multiple bills and e-NACH auto debit via Union Bank. Whether KSEB is on BBPS was not verified; do not claim it.
6. Never open a payment screen or enter a PIN. After the user says they paid, offer to check the page for the paid status.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the last four digits of the consumer number if saving a reminder, and only with consent. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: amount and due date. Then the payment link and whether a reminder is set.

## Sources

https://wss.kseb.in
https://apps.apple.com/us/app/kseb/id6480101275
