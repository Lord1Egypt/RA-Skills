---
name: in-rc-noc-interstate
description: Explain NOC (Form 28) and re-registration when moving a vehicle to another state, plus the BH series option (NOC, inter-state transfer)
homepage: https://vahan.parivahan.gov.in/vahanservice/
metadata:
  {
    "openclaw": { "emoji": "🚗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrants", "salaried"],
        "evidence": "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml",
        "checked": "2026-12-19",
      },
  }
---

# NOC and inter-state re-registration

## When to use

- "dusre state me gaadi le ja raha hu"
- "BH series eligibility"

## What you need

Vehicle number, old and new state, whether the vehicle has a loan, and the owner's Vahan login.
If something is missing, ask for it before starting.

## Steps

1. Ask the old state, new state and whether the vehicle is hypothecated. If it has a loan, the bank's NOC is needed too.
2. Explain the process: apply for NOC (Form 28) from the old RTO, then apply for re-registration in the new state with the NOC. Check the time limit on the portal or with the RTO; do not quote one.
3. Open Vahan citizen services https://vahan.parivahan.gov.in/vahanservice/, log in and find the NOC service for the old state. Read the document list shown.
4. Fill the form fields from the user's papers. Stop at the review page.
5. If the user is eligible for BH series (for example government or defence staff), mention the `in-rc-bh-series` skill as an option.
6. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
7. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.
8. If the portal is down, shows an error or a page that does not match these steps, do not guess. Tell the user, give the linked official page, and suggest trying again later or visiting the RTO.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.


## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/vahanservice/
https://parivahan.gov.in/
