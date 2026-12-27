---
name: in-dl-dl-verify
description: Check that a driving licence number is valid and see its class and status, for employers, cab hirers and parents (DL verify, licence asli hai, DL details).
homepage: https://parivahan.gov.in/parivahan/
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["employers", "fleet-owners", "parents"],
        "evidence": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "checked": "2026-12-19",
      },
  }
---

# Verify a DL is genuine

## When to use

- "is this driving licence valid"
- "driver ka licence asli hai?"
- "Check this driver's DL before I hire him"

## What you need

The DL number and the holder's date of birth, and the holder's consent. Ask for both.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser, select the state, and find the DL details service. It asks for DL number and date of birth, then a captcha. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Read: holder's name, validity dates, vehicle classes and current status.
3. Compare the name and classes with what the user expects (for example transport class for a cab driver).
4. State clearly: a valid record shows the number is real; it does not prove the person is the holder. Ask the user to compare the photo and original card.
5. Alternatively the holder can share the licence from DigiLocker, which verifies the issuer.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the DL number or date of birth. Show only the last four characters back.

## Reply

Answer in the user's language. First line: valid, expired or not found. Then the class and validity, and the next action.

## Sources

https://parivahan.gov.in/parivahan/
https://sarathi.parivahan.gov.in/sarathiservice/
