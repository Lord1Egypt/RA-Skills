---
name: in-challan-fleet
description: Check e-challans for several vehicles or driver-assigned company vehicles and split who is responsible (fleet challan, truck, transporter).
homepage: https://echallan.parivahan.gov.in/index/accused-challan
metadata:
  {
    "openclaw": { "emoji": "🚚", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["shopkeepers", "transporters"],
        "evidence": "https://echallan.parivahan.gov.in/index/accused-challan",
        "checked": "2026-12-19",
      },
  }
---

# Fleet challan monitor

## When to use

- "meri 5 trucks ke challan check karo"
- "Check challans for all my delivery vans"
- "Which driver is responsible for this challan?"

## What you need

The list of vehicle numbers, and if the user wants the split, a driver roster with dates (who drove which vehicle when). Ask the user to confirm they own or manage each vehicle.

## Steps

1. Open https://echallan.parivahan.gov.in/index/accused-challan in the browser.
2. For each vehicle number, look it up one at a time. The portal asks for a captcha each time. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
3. Build one table: vehicle, challan number, date and time, place, offence, amount, status.
4. If the user gave a roster, match each challan date and time to the driver who had the vehicle then, and label it "driver" or "owner to check". This only organises the facts; the owner decides who pays.
5. Do not pay here. For payment use `in-challan-pay`; for a wrong challan use `in-challan-dispute`.
6. Offer a weekly check only if the user says yes; set it as a reminder, not a stored list of numbers.
7. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store driver names, licence numbers or the vehicle list unless the user asks you to remember the list. Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: total pending challans and amount across vehicles. Then the table, then who seems responsible and the next action.

## Sources

https://echallan.parivahan.gov.in/index/accused-challan
