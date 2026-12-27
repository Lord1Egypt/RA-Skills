---
name: in-e-hospital-appointment
description: Book a Karnataka government hospital OPD slot, such as Jayadeva or NIMHANS, via the hospital portal or ABDM (OPD appointment, Jayadeva, Victoria hospital)
homepage: https://abdm.gov.in
metadata:
  {
    "openclaw": { "emoji": "🩺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["patients"],
        "evidence": "https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/",
        "checked": "2026-12-19",
      },
  }
---

# Government hospital OPD appointment

## When to use

- "OPD appointment Victoria"
- "Jayadeva booking"
- "Jayadeva hospital mein appointment book karo"

## What you need

Patient name, the hospital and department, a preferred date, and the ABHA number or mobile number if the portal asks. Ask for what is missing.

## Steps

1. Open the hospital's portal, for example https://jayadevahospital.karnataka.gov.in, or https://abdm.gov.in for ABHA-linked services. The entry notes some URLs did not respond on 2026-12-19.
2. Find the OPD or appointment booking page. If the hospital has no online booking, say so and tell the user to call or visit the OPD counter listed on the hospital page.
3. Ask the user to log in or verify the mobile number. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
4. Pick the department, date and slot, and enter patient details the user gave.
5. Show the booking summary and submit only after approval. Any fee is paid by the user on the official page.
6. Give back the appointment number, date and time, and what to carry.
7. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep medical details or the ABHA number after the booking. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://abdm.gov.in
https://jayadevahospital.karnataka.gov.in
