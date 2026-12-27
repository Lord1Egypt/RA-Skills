---
name: in-challan-state-traffic-police
description: Look up a traffic fine on Maharashtra or Delhi Police portals; Bengaluru guidance (Mumbai e-challan, Delhi traffic fine, BTP)
homepage: https://traffic.delhipolice.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["en", "hi", "kn", "mr"],
        "users": ["urban", "drivers"],
        "evidence": "https://mahatrafficechallan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# City and state traffic police challan portals

## When to use

- "Bengaluru traffic fine check"
- "Mumbai traffic challan dekhna hai"
- "Delhi Police challan status"

## What you need

The city or state, and the vehicle number or challan number. The user must have browser access turned on.

## Steps

1. Pick the portal by the place where the offence happened. Maharashtra and Mumbai: https://mahatrafficechallan.gov.in. Delhi: https://traffic.delhipolice.gov.in.
2. For Bengaluru, the Bengaluru Traffic Police site was not confirmed from here. Ask the user for the official link, or search for the Bengaluru Traffic Police page and check it ends in an official domain before using it.
3. Open the portal in the browser and look up by vehicle number or challan number. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
4. Read the challan number, date, place, offence, amount and status.
5. If the portal shows nothing, also try the national portal https://echallan.parivahan.gov.in/index/accused-challan.
6. Do not pay without the Approval step below.
7. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep vehicle numbers after the answer. Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: number of challans and total amount. Then each challan on one line, then the next action.

## Sources

https://mahatrafficechallan.gov.in
https://traffic.delhipolice.gov.in
https://echallan.parivahan.gov.in/index/accused-challan
