---
name: in-fiber-installation-status
description: Track a new fiber or broadband connection booking and explain the usual timeline (fiber connection kab lagega, installation status).
homepage: https://www.airtel.in
metadata:
  {
    "openclaw": { "emoji": "🛠️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["urban"],
        "evidence": "https://www.tribuneindia.com/news/business/broadband-subscribers-rise-to-995-63-million-in-september-2025-trai",
        "checked": "2026-12-19",
      },
  }
---

# New fiber connection status

## When to use

- "fiber connection kab lagega"
- "Track my broadband installation"
- "Technician did not come, what do I do?"

## What you need

The operator, the booking or request ID, the registered mobile number, and the date of booking.

## Steps

1. Open the operator's selfcare page in the OpenClaw browser, logged in as the user, for example https://www.airtel.in or https://www.jio.com. Find the order or service request tracking page.
2. Read the status, the scheduled visit date and the technician details if shown.
3. If the visit date has passed, or there is no update, tell the user to contact the operator through the app or the number on the booking message and quote the booking ID.
4. Timelines differ by operator and area; say to rely on the date shown, not a general guess.
5. If the page needs an OTP or captcha, the user enters it. If the page is down, ask to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the booking ID, mobile number or address after the session.

## Reply

Answer in the user's language, short, with the key fact first.
First line: current status and the next date. Then what to do if it is late.

## Sources

https://www.airtel.in
https://www.jio.com
https://www.tribuneindia.com/news/business/broadband-subscribers-rise-to-995-63-million-in-september-2025-trai
