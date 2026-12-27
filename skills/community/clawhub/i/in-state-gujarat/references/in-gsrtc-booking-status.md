---
name: in-gsrtc-booking-status
description: Search GSRTC Gujarat state bus timings, check seat availability and ticket status (GSRTC, ST bus, Ahmedabad Rajkot bus, online ticket).
homepage: https://gsrtc.in
metadata:
  {
    "openclaw": { "emoji": "🚌", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["commuters", "rural", "students"],
        "evidence": "https://gsrtc.in",
        "checked": "2026-12-19",
      },
  }
---

# GSRTC bus tickets and status

## When to use

- "Ahmedabad thi Rajkot bus kyare che?"
- "GSRTC bus ka ticket status batao"
- "Is there a GSRTC bus from Surat to Bhuj tonight?"

## What you need

From and to places, the travel date, and for ticket status the ticket details the booking shows. The official app is named 'GSRTC Official'.

## Steps

1. Open the OpenClaw browser and go to https://gsrtc.in.
2. Use the booking or bus search section. Enter the from place, to place and journey date.
3. Read the list of buses: departure time, bus type and seats left, as the page shows them.
4. For ticket status, use the ticket or booking enquiry section and enter the details the page asks for from the user's ticket.
5. Do not go past the seat-selection or payment step. Tell the user to book on gsrtc.in or the app themselves.
6. If the site shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves, or send it in chat for this one use.
7. If the site is down, times out or looks different from these steps, say so, give the official link and ask the user to try again later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep ticket numbers or phone numbers.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short.
Put the key fact first, then the next action.

## Sources

https://gsrtc.in
