---
name: in-aadhaar-update-parents
description: Guide an Aadhaar mobile, address or biometric update for parents and book a UIDAI appointment (Aadhaar update, mobile link, Aadhaar seva kendra).
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["elders", "nris", "parents"],
        "evidence": "https://uidai.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Aadhaar update for parents

## When to use

- "Update mom's Aadhaar mobile number"
- "Aadhaar mein number badalna hai"
- "Papa ka Aadhaar address kaise badlein?"

## What you need

Which update is needed (mobile number, address, biometrics) and who it is for.
The parent's own login: Aadhaar number and an OTP on their registered mobile. Ask the user to have that phone with them. If the mobile number is not linked or the old one is lost, say that an enrolment centre visit is needed.

## Steps

1. Ask what must change. Mobile number and biometrics are done in person at an Aadhaar centre; address and name changes may be possible online. Check the current rules on https://uidai.gov.in before promising either.
2. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser and let the user log in themselves with Aadhaar number, captcha and OTP.
3. For a mobile or biometric update, open the appointment booking option on the portal and read out the centre, date and time options. Choose only what the user picks.
4. For an address update, open the address update option, read which documents the portal accepts, and ask the user to upload the document themselves.
5. Fill only the fields the user confirmed. Stop before the final submit and follow the Approval section.
6. After submission, read the update request number (URN) back and tell the user to keep it to track the request on the portal.
7. If the portal is down, shows a changed layout or an error, stop, say so, and send the user to https://uidai.gov.in to check the current process.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar numbers, OTPs or captcha values; show only the last four digits back. Do not keep the update request number after the task unless the user asks.

## Reply

Reply in the user's language, short. First line: what can be done online and what needs a centre visit. Then the next action, for example the appointment slot to confirm.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
