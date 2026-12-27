---
name: in-driving-licence-nri
description: Guide driving licence renewal, IDP, vehicle transfer and insurance for NRIs using the Parivahan portal (DL renewal, RC transfer, Parivahan, sarathi).
homepage: https://parivahan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://parivahan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Driving licence and vehicle in India for NRIs

## When to use

- "Renew DL while abroad"
- "Videsh se DL renewal"
- "Gaadi ka RC transfer kaise karein?"

## What you need

What is needed (renew DL, International Driving Permit, vehicle transfer, insurance), the state of the RTO, and the DL or vehicle number. Ask the user to log in themselves.

## Steps

1. Open https://parivahan.gov.in in the OpenClaw browser and go to the licence or vehicle service the user needs.
2. For DL renewal, choose the driving licence services page for the user's state, enter the DL number and date of birth the user gives, and read what the page asks next (form, photo, fee, an in-person visit).
3. Read out any rule that requires the person to be present, such as biometrics or a test. Say plainly that some steps cannot be done from abroad and may need an authorised person or a visit.
4. For vehicle transfer, read the vehicle services page and list the forms and documents it asks for. Do not quote fees from memory; read them off the page.
5. For IDP and insurance, explain that the IDP is issued by the RTO and that insurance renews with the insurer; send the user to the official page or insurer.
6. On captcha or OTP, stop and ask the user to type it. If the page is down, shows a changed layout or is slow, stop and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the DL number, RC number, Aadhaar or mobile OTPs; show only the last four characters of a number.

## Reply

Reply in the user's language. First line: what can be done online and what needs a visit. Then the next step.

## Sources

https://parivahan.gov.in
