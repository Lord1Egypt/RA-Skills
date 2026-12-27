---
name: in-dl-digilocker-dl
description: Get your driving licence or RC in DigiLocker or the mParivahan app and show a digital copy at a police check (DigiLocker DL, virtual RC, digital licence).
homepage: https://www.digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "📱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "elders"],
        "evidence": "https://informatics.nic.in/uploads/infocus/99cefadc_mparivahan.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Get a DL or RC in DigiLocker

## When to use

- "DigiLocker me licence kaise dikhaye"
- "digital RC police accept karti hai?"
- "How do I get my driving licence in DigiLocker?"

## What you need

DigiLocker login (the phone linked to Aadhaar gets an OTP), the DL or RC number, and the user's browser on their own machine.

## Steps

1. Open https://www.digilocker.gov.in in the browser and let the user sign in; the user types the OTP.
2. Search the issued documents for Driving Licence or Registration of Motor Vehicle, with the Ministry of Road Transport and Highways as issuer, and enter the number the user gives.
3. Show the user the digital copy that appears and tell them where to find it in the app.
4. For the mParivahan app (Play Store id com.nic.mparivahan), give steps only; do not install it for the user.
5. On police acceptance: the legal validity was not confirmed here. Tell the user to check the rule text on the official pages, and to carry the original if in doubt. See `in-challan-police-stop-rights`.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the OTP or Aadhaar number. Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: done or not done, and where the copy is. Then next action.

## Sources

https://www.digilocker.gov.in
https://informatics.nic.in/uploads/infocus/99cefadc_mparivahan.pdf
