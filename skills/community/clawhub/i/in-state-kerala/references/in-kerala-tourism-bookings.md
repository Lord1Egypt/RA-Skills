---
name: in-kerala-tourism-bookings
description: Guide a Sabarimala virtual queue or Guruvayur vazhipadu booking and KTDC stays on the official sites (Sabarimala darshan, Guruvayur, KTDC).
homepage: https://guruvayurdevaswom.in
metadata:
  {
    "openclaw": {
      "emoji": "🛕",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-kerala",
      "access": "browser_login",
      "languages": [
        "ml",
        "en"
      ],
      "users": [
        "devotees",
        "tourists"
      ],
      "evidence": "https://sabarimalaonline.org",
      "checked": "2026-12-19"
    }
  }
---

# Sabarimala, Guruvayur and tourism bookings

## When to use

- "Sabarimala virtual queue"
- "Guruvayur vazhipadu booking"
- "ശബരിമല ദർശനത്തിന് വെർച്വൽ ക്യൂ ബുക്ക് ചെയ്യണം"
- "Sabarimala darshan ke liye virtual queue booking karni hai"

## What you need

Which service: Sabarimala virtual queue, Guruvayur vazhipadu or a KTDC stay.
The date, number of people and the details the page asks for. The user logs in or registers themselves.

## Steps

1. For Sabarimala, open https://sabarimalaonline.org. It returned 403 to a script when checked, so in the OpenClaw browser it may still work; if it does not, tell the user and ask them to check the page directly.
2. For Guruvayur, open https://guruvayurdevaswom.in (live when checked) and find the online vazhipadu or darshan booking option. Pick the offering and date from the choices listed.
3. Ask the user to log in or register. Fill only the fields the page asks for, from what the user has given. Never invent pilgrim details.
4. Read the date, slot, count and amount shown. Wait for approval, then submit and read out the booking or queue reference.
5. For KTDC, use only the KTDC link the user gives or one found on an official Kerala tourism page; otherwise say you could not confirm the booking page.
6. If the page shows a quota full message, a closed season or an error, report it as is and do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
Give the booking status, date and slot first, then the reference and what the user must carry. Pilgrims may need to carry the printed or saved booking.

## Sources

https://sabarimalaonline.org
https://guruvayurdevaswom.in
