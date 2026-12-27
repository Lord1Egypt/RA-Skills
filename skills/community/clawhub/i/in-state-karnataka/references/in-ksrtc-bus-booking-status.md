---
name: in-ksrtc-bus-booking-status
description: Check KSRTC or BMTC bus availability, booking status, refund and Shakti pass rules (KSRTC, BMTC, bus ticket, refund, Shakti)
homepage: https://ksrtc.in
metadata: {"openclaw": {"emoji": "🚌", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-karnataka", "access": "browser_login", "languages": ["kn", "en"], "users": ["commuters"], "evidence": "https://ksrtc.in/", "checked": "2026-12-19"}}
---

# Ksrtc bus booking status

## When to use

- "KSRTC Mysuru bus ticket"
- "BMTC route to Majestic"
- "KSRTC Mysuru bus ticket kab hai?"

## What you need

The route (from, to), date, and for a booking the ticket number or PNR and the mobile number used.

## Steps

1. Open https://ksrtc.in for KSRTC and https://mybmtc.karnataka.gov.in for BMTC. Open the page in the OpenClaw browser. The user logs in themselves; if the login needs an OTP or captcha, ask the user to type it. Searching may need no login.
2. For availability, enter from, to and date and read the services, times, fares and seats shown.
3. For booking status or refund, open the ticket or cancellation page, enter the ticket number and read the status.
4. For Shakti rules, read the notice on the official pages. Do not state conditions from memory.
5. Chalo and Tummoc data are not open, so do not use them.
6. If the page is down, times out or looks different from these steps, do not guess: tell the user, give the linked official page and ask them to try later or visit the office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, Kannada, Hindi or English, short, with the key fact first (status, amount, due date or eligibility), then the next action.
If you could not confirm something on the official page, say so and give the link.

## Sources

https://ksrtc.in/
https://mybmtc.karnataka.gov.in
