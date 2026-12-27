---
name: in-aadhaar-order-pvc
description: Order the Aadhaar PVC card and track delivery (Aadhaar PVC card, Aadhaar card order, plastic card, PVC card status)
homepage: https://myaadhaar.uidai.gov.in/genricPVC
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
      "area": "identity-docs",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/aadhaar-is-the-worlds-largest-biometricidentity-system-with-approximately-134-crorelive-aadhaar-holders/",
      "checked": "2026-12-19"
    }
  }
---

# Order Aadhaar PVC card

## When to use

- "Aadhaar PVC card order karna hai"
- "Order my Aadhaar PVC card and track it"
- "आधार पीवीसी कार्ड ऑर्डर करना है"

## What you need

The user's login on myAadhaar, and a mobile number to receive the OTP; the card is posted to the address on Aadhaar.

## Steps

1. Tell the user the fee: Rs 50 (as listed for the PVC order); check it on the order page before paying.
2. Open https://myaadhaar.uidai.gov.in/genricPVC in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. The page is also linked from https://uidai.gov.in.
3. Confirm the delivery address shown with the user. If it is wrong, suggest `in-aadhaar-address-update` first.
4. Go to the payment step. The user pays on the payment page themselves; never enter a UPI or card PIN.
5. After payment, give the order or SRN number from the page, and check delivery status on the same site when asked.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Show the address and the amount before the payment step.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in/genricPVC
https://uidai.gov.in
