---
name: in-train-arrival-alert
description: Alert the user before the train reaches their station or destination using NTES live status, so they do not oversleep (wake me, station alert).
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "⏰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "night-travellers", "women"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Train arrival alert

## When to use

- "mere station se pehle jaga dena"
- "wake me before Kota"
- "Destination aane se 30 minute pehle bata dena"

## What you need

Train number, the user's journey date, the station to alert for and how many minutes before. Optionally the PNR from a ticket the user sends.

## Steps

1. Confirm the train, date, station and lead time with the user, and ask if their phone alarm is also set; you are a backup, not the only alarm.
2. Check the live status at https://enquiry.indianrail.gov.in/mntes/ (see `in-train-running-status`) for the train's expected arrival at the station. This is a read-only look at a public page; no login is used.
3. Compute the alert time as expected arrival minus the lead time, and re-check as the train approaches because delays change it.
4. Send the alert message at that time. If status cannot be read, tell the user at once to rely on station announcements and their own alarm.
5. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Short alert: station, expected time, minutes left. Warn that live data can lag.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://enquiry.indianrail.gov.in/mntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
