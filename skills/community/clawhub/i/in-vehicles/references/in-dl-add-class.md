---
name: in-dl-add-class
description: Add a vehicle class like LMV or MCWG, or a transport endorsement, to a driving licence on Sarathi (licence me car add, endorsement, commercial class).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "🏍️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "gig-workers"],
        "evidence": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "checked": "2026-12-19",
      },
  }
---

# Add a vehicle class to a driving licence

## When to use

- "bike licence me car add karna hai"
- "add LMV to my DL"
- "I want to drive a taxi, add commercial class to my licence"

## What you need

Driving licence number, date of birth, the class to add, and the state. The user must have browser access on.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser and select the user's state. Use the state where the licence was issued unless the page says otherwise. The portal is state-wise and needs a captcha or OTP to log in; If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Find the service for adding a class or endorsement to a licence under the Driving Licence services. The menu name may differ by state.
3. Enter the DL number and date of birth. Read out the documents, eligibility and fee the page lists for the class asked. Do not quote them from memory.
4. Ask whether a driving test or a medical form is needed for this class, as the page says; if a test slot is needed, offer to look at available slots.
5. Fill the form with the user's details after they confirm each one, and stop before submit.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: the class being added and whether a test is needed. Then documents, fee as shown on the page, and next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
