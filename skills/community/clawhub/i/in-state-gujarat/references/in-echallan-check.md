---
name: in-echallan-check
description: Check pending traffic e-challans for a Gujarat vehicle number on the Parivahan echallan site (e-challan, challan check, GJ vehicle, traffic fine)
homepage: https://echallan.parivahan.gov.in
metadata:
  {"openclaw": {"emoji": "🚦", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["drivers", "vehicle owners"], "evidence": "https://ianslive.in/gujarats-traffic-e-challan-system-sees-digital-leap-as-bbps-payments-cross-rs-18-lakh--20251126182502", "checked": "2026-12-19"}}
---

# Check e-challan

## When to use

- "mara gadi par challan che?"
- "Challan check GJ01 AB 1234"
- "Gaadi ka pending challan dekho"

## What you need

The vehicle number. The page may also ask for the chassis or engine last digits, or the challan number.

## Steps

1. Open https://echallan.parivahan.gov.in in the OpenClaw browser and choose the check challan status option.
2. Enter the vehicle number the user gave, plus the other field the page asks for. This national page uses a captcha. Ask the user to type it. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves.
3. Read each challan: challan number, date, place, offence, amount and status (pending or paid) as shown.
4. If none is found, say so, and say that a challan from another state or a new one may not show yet.
5. Do not pay here. For payment offer `in-echallan-pay`; for a wrong challan offer `in-echallan-dispute`.
6. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep no vehicle number or owner name after the answer unless the user asks for reminders.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://echallan.parivahan.gov.in
