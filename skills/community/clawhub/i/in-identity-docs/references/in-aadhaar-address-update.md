---
name: in-aadhaar-address-update
description: Update the address on Aadhaar online with a supporting document and OTP (Aadhaar address change, address update, myAadhaar, POA, shifted)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🏠",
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
        "en",
        "mr"
      ],
      "users": [
        "migrants",
        "renters",
        "students"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/aadhaar-is-the-worlds-largest-biometricidentity-system-with-approximately-134-crorelive-aadhaar-holders/",
      "checked": "2026-12-19"
    }
  }
---

# Update Aadhaar address online

## When to use

- "Aadhaar me address change karna hai"
- "I migrated to Pune, update my address on Aadhaar"
- "आधार में नया पता कैसे जोड़ूँ?"

## What you need

The user's login on myAadhaar (Aadhaar number or VID plus OTP to the registered mobile) and a clear scan of an accepted proof of address in the new name and address. If they have no registered mobile, they must visit an Aadhaar centre instead (see `in-aadhaar-centre-finder`).

## Steps

1. Ask which address document the user has. Check the accepted proof list on https://uidai.gov.in; if unsure, say to check it there.
2. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Choose the address update service.
3. Read the current address shown on the page. Ask the user to type the new address, or read it from the document they send. Compare it with the document and flag any mismatch.
4. Upload the document scan when the page asks. If the scan is rejected, tell the user the reason shown and ask for a clearer file.
5. Read the fee shown on the page before the payment step. https://uidai.gov.in lists Rs 75; confirm the amount on screen and tell the user. If the page says the update is free, say so.
6. Show the user the final address, document and fee. After the yes, submit. The user pays on the payment page themselves.
7. Note the URN shown after submission and tell the user; use `in-aadhaar-status` to track it.
8. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Show the new address, the document name and the fee before submitting.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
