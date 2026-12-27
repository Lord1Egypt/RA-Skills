---
name: in-electricity-complaint
description: File a power cut, meter or wrong bill complaint with the discom and know the escalation to CGRF and Ombudsman (bijli, light nahi, discom, BSES, MSEDCL)
homepage: https://www.bsesdelhi.com/
metadata:
  {
    "openclaw": {
      "emoji": "💡",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "civic-complaints",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "households",
        "farmers",
        "shopkeepers"
      ],
      "evidence": "https://cercind.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Electricity outage or billing complaint

## When to use

- "Light nahi hai 2 din se, complaint karo"
- "Bijli bill zyada aaya hai"
- "Meter reading wrong in my bill"

## What you need

The consumer number, the discom name, the problem and since when, a photo of the bill or meter, and the user's login if the portal needs one.

## Steps

1. Ask which discom serves the user and for the consumer number from the bill.
2. Open the discom's own portal. Examples from the pack: https://www.bsesdelhi.com/ and https://mahadiscom.in/ . For other discoms, ask the user for the website on the bill; do not guess one.
3. Use the complaint or grievance section. For an outage, give the consumer number, address and since when. For billing, give the bill month, units, amount and what is wrong.
4. If a login, captcha or OTP is needed, ask the user to do it themselves. There is no open API.
5. Read out the complaint number. Tell the user to keep it.
6. If the discom does not fix it in its stated time, explain the next step: the Consumer Grievance Redressal Forum (CGRF) of the discom, then the Electricity Ombudsman. Tell the user to check the discom website and https://cercind.gov.in/ for the process.
7. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: complaint filed with number, or what is missing. Then the escalation step.

## Sources

https://cercind.gov.in/
https://www.bsesdelhi.com/
https://mahadiscom.in/
