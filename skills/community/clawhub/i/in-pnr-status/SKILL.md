---
name: in-pnr-status
description: Check the current status of an Indian Railways PNR: berth, coach, waitlist and chart (PNR status, WL, RAC, chart prepared).
homepage: https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html
metadata:
  {
    "openclaw": { "emoji": "🎫", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "everyday-travellers", "students"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=1703201",
        "checked": "2026-12-19",
      },
  }
---

# PNR status

## When to use

- "PNR 4521367890 ka status batao"
- "meri ticket confirm hui?"
- "What is the status of my PNR?"

## What you need

The 10-digit PNR. If the user sends a ticket photo or SMS, read the PNR from it and confirm it. Never guess a digit.

## Steps

1. Open https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html in the browser. This is a read-only look at a public page; no login is used.
2. Type the PNR in the PNR field, then the captcha. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it.
3. Read: train number and name, date, boarding and destination, class, chart status, and for each passenger the booking status and current status (CNF, RAC, WL number) with coach and berth if given.
4. If the page says the PNR is invalid or flushed, tell the user the journey may be old or the number wrong; ask them to recheck it.
5. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it. No official API exists; do not use unofficial sites or scrapers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Give each passenger's current status first, then chart status, then the next action.

## Sources

https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html
https://enquiry.indianrail.gov.in/ntes/
