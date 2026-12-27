---
name: in-driving-licence-status
description: Check learner or driving licence status, renewal, address change and test slot on Sarathi Parivahan for Kerala (DL, RTO, licence renewal)
homepage: https://sarathi.parivahan.gov.in
metadata:
  {
    "openclaw": {"emoji": "🪪", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["gig workers", "students", "drivers"],
        "evidence": "https://www.onmanorama.com/news/kerala/2020/06/26/kerala-seeks-to-plug-loopholes-in-vehicle-registration-portal.html",
        "checked": "2026-12-19",
      },
  }
---

# Driving licence services and status

## When to use

- "Licence renewal eppol?"
- "DL test slot booking Kerala"
- "ഡ്രൈവിംഗ് ലൈസൻസ് പുതുക്കണം"

## What you need

The application number or licence number and date of birth, the service wanted, and the user's own login or OTP.

## Steps

1. Open https://sarathi.parivahan.gov.in in the OpenClaw browser and choose the state Kerala.
2. Pick the service the user wants: learner licence, driving licence, renewal, address change, or application status.
3. For status, enter the application number and date of birth the user gave, then read the status and any pending step.
4. For renewal or address change, list the documents and fee exactly as the page shows. Do not quote them from memory.
5. For a driving test slot, open the slot booking option, read the available dates the page shows and let the user pick. Booking is an action; follow the Approval section.
6. The user signs in or types any OTP themselves.
7. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the full licence number or date of birth after the reply; show the last four characters only. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: licence or application status and validity date if shown. Then the next step and any fee from the page.

## Sources

https://sarathi.parivahan.gov.in
