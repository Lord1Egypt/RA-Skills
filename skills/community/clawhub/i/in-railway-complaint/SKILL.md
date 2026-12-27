---
name: in-railway-complaint
description: File and track a RailMadad complaint about coach cleanliness, food, staff or refund (RailMadad, 139, train complaint, safai, TTE).
homepage: https://railmadad.indianrailways.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🚆", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["travellers"],
        "evidence": "https://railmadad.indianrailways.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Railway complaint (RailMadad)

## When to use

- "Train me safai nahi hai"
- "TTE ne paise maange"
- "Complaint about food on my train"

## What you need

PNR or train number and date, coach and berth, what the problem is, and a photo if the user has one. Ask for any missing item.

## Steps

1. Classify the complaint: cleanliness, food, staff conduct, coach or refund. Pick the matching type on the portal.
2. Open https://railmadad.indianrailways.gov.in/ in the OpenClaw browser. Login is by OTP, so ask the user to enter it. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
3. Fill the form: PNR or train number, date, coach, the complaint type, and a short factual description from the user. Attach only photos the user sends.
4. After submitting, read out the complaint reference number and tell the user to check status on the same site with it.
5. If the matter is urgent, tell the user the railway helpline 139 exists, as the portal lists it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://railmadad.indianrailways.gov.in/
