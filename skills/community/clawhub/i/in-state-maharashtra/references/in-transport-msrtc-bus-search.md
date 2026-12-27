---
name: in-transport-msrtc-bus-search
description: Find a Maharashtra ST bus route, timing and fare and open the MSRTC booking page (MSRTC, ST bus, Lalpari, bus booking, Shivneri, ST timetable).
homepage: https://msrtc.maharashtra.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🚌",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-maharashtra",
      "access": "browser_login",
      "languages": [
        "mr",
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "rural",
        "students"
      ],
      "evidence": "https://msrtc.maharashtra.gov.in/GeneralPages/Home.aspx",
      "checked": "2026-12-19"
    }
  }
---

# Find an MSRTC (ST) bus, timing and fare

## When to use

- "Pune te Nagpur ST bus"
- "ST kiti vajta sutate?"
- "Kal subah Pune se Kolhapur ki bus dikhao"

## What you need

The from and to places, the travel date, the preferred time and the number of passengers.

## Steps

1. Ask for from, to, date and passengers.
2. Open https://msrtc.maharashtra.gov.in/GeneralPages/Home.aspx in the OpenClaw browser and use the bus search or the booking link it offers. The public booking site public.msrtcors.com did not respond on 2026-12-19; try it only if the home page links to it.
3. Read the results: service type, departure and arrival times, fare and seats. Report only what the page shows.
4. Booking needs login and OTP; ask the user to log in and type the OTP.
5. Before any seat selection that submits or any payment, follow the Approval section.
6. If the site is down, times out, blocks the browser or looks different from these steps, stop, say so, link the official page and ask the user to check it or retry later; do not guess a field or a button.
   If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep OTPs, passwords or uploaded documents after the task; keep only the application or reference number if the user agrees.

## Reply

Reply in the user's language, short, with the key fact first (status, amount, due date or answer), then the next action.
If the official page could not be read or does not say something, state that and link it; do not fill the gap.

## Sources

https://msrtc.maharashtra.gov.in/GeneralPages/Home.aspx
https://msrtc.maharashtra.gov.in
https://public.msrtcors.com
