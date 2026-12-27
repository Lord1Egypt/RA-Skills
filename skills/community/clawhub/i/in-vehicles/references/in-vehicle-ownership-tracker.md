---
name: in-vehicle-ownership-tracker
description: Track insurance, PUC, tax, FASTag and challans for the user's vehicles and send reminders (vehicle papers, expiry reminder, my vehicles)
homepage: https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families", "farmers", "owners"],
        "evidence": "https://informatics.nic.in/uploads/infocus/99cefadc_mparivahan.pdf",
        "checked": "2026-12-19",
      },
  }
---

# My vehicles dashboard

## When to use

- "meri sab gaadiyon ka reminder"
- "track all papers"

## What you need

Each vehicle number and its papers: insurance, PUC, fitness, tax, FASTag and driving licence expiry dates, if the user has them.
If something is missing, ask for it before starting.

## Steps

1. Ask the user for each vehicle number. Keep a short list in the chat; ask before saving anything.
2. For each vehicle, open the Vahan page https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml and read insurance and PUC validity. The user types any captcha.
3. Ask the user for tax, fitness, FASTag and driving licence dates, or read them from papers the user sends.
4. Check for challans using the Parivahan eChallan lookup, opened from https://parivahan.gov.in/.
5. Show a table: vehicle, paper, expiry date, days left. Put the earliest expiry first.
6. Offer reminders 30 and 7 days before each expiry. Create them only after the user says yes.
7. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
8. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the vehicle number, paper type and expiry date, and only if the user agrees.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
https://parivahan.gov.in/
