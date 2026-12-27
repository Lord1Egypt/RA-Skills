---
name: in-check-upi-handle
description: Check that the UPI ID a stock broker gave for payment ends in a SEBI-verified handle before sending money (SEBI UPI handle, broker payment, scam).
homepage: https://www.sebi.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "💳",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "traders"
      ],
      "evidence": "https://www.sebi.gov.in/investor.html",
      "checked": "2026-12-19"
    }
  }
---

# Verify SEBI-registered UPI handle

## When to use

- "broker ne ye UPI ID di sahi hai?"
- "Is this UPI ID safe to pay my broker?"
- "SEBI verified UPI handle list dikhao"

## What you need

The UPI ID the user was given and the broker's name.
Ask for a screenshot of where the broker gave it.

## Steps

1. Ask for the UPI ID and the broker name. Look only at the part after the @.
2. Open https://www.sebi.gov.in/ and find the SEBI page listing verified UPI handles for brokers. Search the site if the link is not on the front page.
3. Compare the handle after the @ with the list. Also check the broker is registered, using the `in-check-adviser` skill.
4. If the handle is not on the list, tell the user not to pay and to confirm through the broker's official app or website.
5. Never open a UPI app, send a payment or scan a QR code. If the page is down, give the link and say to check by hand.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: handle found or not found on the SEBI list. Then what the user should do.

## Sources

https://www.sebi.gov.in/
https://www.sebi.gov.in/investor.html
