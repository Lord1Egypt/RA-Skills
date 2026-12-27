---
name: in-dl-status-2
description: Check a learner, driving licence or RC application status on Sarathi with the application number (DL status, LL status, licence kab aayega)
homepage: https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers"],
        "evidence": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "checked": "2026-12-19",
      },
  }
---

# Application status tracker

## When to use

- "mera DL application ka status"
- "licence kab aayega"
- "Check the status of my learner licence application"

## What you need

The application number and date of birth, and the state. Ask which application: learner licence, DL or RC.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do in the browser and select the state.
2. Open the application status service and enter the application number and date of birth. For an RC, the Vahan site may be needed: https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
3. Read the status and the date of the last step. If it says a step is pending (test, payment, document), say which one.
4. If the card is printed or dispatched, offer `in-dl-dl-smartcard`.
5. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: the status as shown. Then the pending step and the next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do
https://sarathi.parivahan.gov.in/sarathiservice/
