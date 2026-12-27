---
name: in-pmjay-cover-balance
description: Check remaining Ayushman Bharat PM-JAY Rs 5 lakh family cover and past claims (Ayushman card balance, PMJAY, cashless cover, claim history).
homepage: https://beneficiary.nha.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["poor families"],
        "evidence": "https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/",
        "checked": "2026-12-19",
      },
  }
---

# Check remaining PM-JAY cover

## When to use

- "Ayushman me kitna paisa bacha hai"
- "How much of my Rs 5 lakh Ayushman cover is left?"
- "Show past claims on my family's Ayushman card"

## What you need

The user's own login on the beneficiary portal (mobile number and OTP), and the card holder's name or card number.
The page for cover details is not guaranteed to exist for every state, so ask the user to confirm what they see.

## Steps

1. Open the beneficiary portal at https://beneficiary.nha.gov.in/ in the OpenClaw browser.
2. Ask the user to log in. They type the mobile number, the OTP and any captcha themselves. Do not read OTPs from other apps.
3. Look for a "cover details" or claims page for the family card. Read: card holder, family members, cover available, cover used, and each past claim's hospital, date and amount.
4. If no such page exists or it shows an error, do not guess a balance. Tell the user the portal does not show it and say to ask the hospital's Ayushman help desk or check the official page linked below.
5. If the portal is down or has changed, stop, say so, and suggest trying later. Do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first.
Lead with the cover left and cover used for the family.
Then list recent claims in one line each.
If the figure was not visible, say so first.

## Sources

https://beneficiary.nha.gov.in/
https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/
