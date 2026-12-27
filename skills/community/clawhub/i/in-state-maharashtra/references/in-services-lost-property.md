---
name: in-services-lost-property
description: File a lost mobile or item report on the Maharashtra Police citizen portal (lost property, mobile harvla, e-complaint)
homepage: https://citizen.mahapolice.gov.in
metadata:
  {
    "openclaw": { "emoji": "📱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["everyone"],
        "evidence": "https://citizen.mahapolice.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Lost property report

## When to use

- "mobile harvla"
- "Mera phone kho gaya hai, report kaise karu"
- "File a lost item report in Maharashtra"

## What you need

What was lost, when and where, IMEI or serial numbers if any, the user's ID and mobile for OTP login.

## Steps

1. Open https://citizen.mahapolice.gov.in in the OpenClaw browser and ask the user to log in or register, typing OTP and captcha themselves.
2. Find the lost article or lost property report option. If it is not visible, search the menu before saying it is unavailable.
3. Fill item type, description, date, time and place, and IMEI or identifiers the user provides. Ask for what is missing; do not guess.
4. Show the full report, and after approval submit. Save the acknowledgement number and tell the user to keep the copy for insurance or SIM block requests.
5. If the item was stolen rather than lost, say it may need an FIR instead, and suggest the in-services-police-mumbai-fir skill.
6. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep IMEI numbers or ID numbers after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://citizen.mahapolice.gov.in
