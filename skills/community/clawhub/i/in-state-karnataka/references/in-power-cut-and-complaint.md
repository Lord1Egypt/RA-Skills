---
name: in-power-cut-and-complaint
description: Find the BESCOM planned outage schedule and file a fault or transformer complaint, helpline 1912 (power cut, current illa, BESCOM, transformer).
homepage: https://bescom.karnataka.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🔌",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "farmers",
        "households",
        "shopkeepers"
      ],
      "evidence": "https://bescom.karnataka.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# BESCOM power cut schedule and complaint

## When to use

- "current illa yaavaga barutte"
- "BESCOM power cut area"
- "Current illa yaavaga barutte, nanna area"
- "Bijli ki shikayat BESCOM"

## What you need

The area or locality, the RR number or account ID, and what is wrong (planned cut, fault, transformer failure). The user types any OTP themselves.

## Steps

1. Open https://bescom.karnataka.gov.in and look for the planned outage notices. Find the locality and date and read the time window. If the page is down or changed, say so.
2. If the cut is not planned, tell the user to call the helpline 1912 from the entry, and to check the number on the BESCOM page.
3. For an online complaint, open the complaint form from the BESCOM page. There is no API.
4. Fill only what the user gives: RR number, address, complaint type. Show every field and wait for the user to confirm.
5. If a captcha or OTP appears, stop and let the user type it.
6. After the user approves, submit once, read the complaint number and give it back.
7. For a fallen wire or sparks, tell the user to keep away and call the helpline at once.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep RR numbers tied to a name or phone numbers after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: the outage time or complaint number, then the next step.

## Sources

https://bescom.karnataka.gov.in/
