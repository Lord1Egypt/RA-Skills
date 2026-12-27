---
name: in-aadhaar-virtual-id
description: Generate or retrieve a 16-digit Aadhaar Virtual ID (VID) to share instead of the Aadhaar number (VID generate, Virtual ID, GVID)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🛡️",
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
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Generate Virtual ID

## When to use

- "VID generate karo"
- "Make a Virtual ID for my Aadhaar"
- "आधार का वर्चुअल आईडी बनाना है"

## What you need

The user's login on myAadhaar (OTP on the registered mobile). A mobile SMS route also exists: SMS GVID to 1947, per the UIDAI page; the user sends it from their registered mobile.

## Steps

1. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Open Generate VID.
2. Choose generate or retrieve, as the user asks.
3. Ask the user to type the OTP. Read the confirmation shown.
4. Tell the user the 16-digit VID goes to the agency in place of the Aadhaar number, and a new VID replaces the old one.
5. If the user cannot use the website, tell them to check the SMS steps on https://uidai.gov.in.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Do not copy the VID to memory or into messages to third parties.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
