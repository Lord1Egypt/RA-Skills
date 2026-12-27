---
name: in-challan-check
description: Check pending e-challans for a vehicle number, licence number or challan number on the Parivahan eChallan portal (challan status, traffic fine, gaadi challan).
homepage: https://echallan.parivahan.gov.in/index/accused-challan
metadata:
  {
    "openclaw": { "emoji": "🚦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://echallan.parivahan.gov.in/index/accused-challan",
        "checked": "2026-12-19",
      },
  }
---

# Check challans by vehicle number

## When to use

- "meri gaadi pe koi challan hai?"
- "challan status MH12" (with a vehicle number)
- "Check if my licence has any pending challan"

## What you need

The vehicle number, driving licence number or challan number. Ask which one if missing. The user must have browser access turned on.

## Steps

1. Open https://echallan.parivahan.gov.in/index/accused-challan in the OpenClaw browser.
2. Choose the lookup type that matches what the user gave: challan number, vehicle number or driving licence number. Enter it. Fill any extra field the page asks for from what the user gave; ask for the rest.
3. The portal asks for a captcha. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
4. Read the result list: challan number, date, place, offence, amount and status (pending, paid or in court). If the list is empty, say that no challan shows on this portal; some city or state challans may sit on their own portals, see `in-challan-state-traffic-police`.
5. Do not pay anything here. If the user wants to pay, use `in-challan-pay`.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show the user the full vehicle or licence number only in this chat. Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: number of pending challans and the total amount, or "no challan found". Then one line per challan. End with the next action (pay or dispute).

## Sources

https://echallan.parivahan.gov.in/index/accused-challan
