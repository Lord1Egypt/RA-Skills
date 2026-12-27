---
name: in-aadhaar-lock-biometrics
description: Lock or unlock Aadhaar biometrics or the Aadhaar number to prevent misuse (biometric lock, Aadhaar lock, UIDAI, fingerprint lock)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🔒",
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
        "elders",
        "everyone"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Lock/unlock Aadhaar biometrics

## When to use

- "Aadhaar biometric lock kaise kare"
- "Lock my Aadhaar biometrics"
- "आधार बायोमेट्रिक लॉक करना है"

## What you need

The user's login on myAadhaar (OTP on the registered mobile), and whether they want to lock or unlock.

## Steps

1. Explain what happens: a locked Aadhaar cannot be used for fingerprint, iris or face authentication until unlocked. Unlock it before any service that needs biometrics, such as an Aadhaar centre update, and lock again after.
2. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Open Lock/Unlock Biometrics.
3. Read the current state (locked or unlocked) and tell the user.
4. Show the user the change you are about to make. After the yes, press the lock or unlock button, and enter nothing for the user.
5. Read the confirmation message back to the user.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Name the exact change: lock or unlock, and for how long if the page asks.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
