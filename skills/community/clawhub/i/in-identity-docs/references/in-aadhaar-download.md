---
name: in-aadhaar-download
description: Download e-Aadhaar, masked or full, with OTP and open the PDF password (Aadhaar download, e-Aadhaar, masked Aadhaar, DigiLocker)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "⬇️",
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
        "mr",
        "ta"
      ],
      "users": [
        "all adults",
        "migrants",
        "students"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/aadhaar-is-the-worlds-largest-biometricidentity-system-with-approximately-134-crorelive-aadhaar-holders/",
      "checked": "2026-12-19"
    }
  }
---

# Download e-Aadhaar

## When to use

- "Aadhaar download karna hai"
- "e-Aadhaar password kya hai?"
- "Download my masked Aadhaar PDF"

## What you need

The user's login on myAadhaar (Aadhaar number or VID, captcha, OTP on the registered mobile). Ask whether they want masked or full.

## Steps

1. Recommend the masked copy unless the user needs the full number, since it hides the first 8 digits.
2. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Open Download Aadhaar.
3. Choose masked or full as the user said, then download the PDF to the browser's download folder.
4. Tell the user the PDF password: the first 4 letters of the name in capitals plus the year of birth (YYYY). If it does not open, use `in-aadhaar-pdf-password`.
5. The user can also get Aadhaar through DigiLocker; mention it only as an option.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Do not forward or upload the downloaded PDF anywhere without a yes.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
