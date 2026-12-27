---
name: in-edaakhil-file
description: Prepare and file a consumer complaint on e-Jagriti (earlier e-Daakhil) at the district, state or national commission (consumer court, e-Daakhil, notice)
homepage: https://e-jagriti.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🏛️",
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
        "consumers",
        "patients",
        "buyers"
      ],
      "evidence": "https://www.tribuneindia.com/news/india/1-50-lakh-consumer-grievances-out-of-1-62-lakh-cases-disposed-of-via-e-jagriti-portal-in-2025-mos/",
      "checked": "2026-12-19"
    }
  }
---

# File a consumer case on e-Jagriti

## When to use

- "Consumer court me case karna hai"
- "e-Daakhil kaise bharun"
- "File a consumer complaint against a builder"

## What you need

The user's login on e-Jagriti, the opposite party's name and address, claim value, bills and proof, any earlier notice and reply, and money for the fee.

## Steps

1. Collect facts: dates, what was bought or promised, what went wrong, the relief asked, and the claim value. Use `in-edaakhil-fee` to find the forum and fee.
2. Check proof: invoice, payment record, the legal notice or complaint sent before and any reply. Ask for missing documents.
3. Draft the complaint text: parties, facts in date order, deficiency or unfair practice, relief. Show it to the user.
4. Open https://e-jagriti.gov.in/ in the browser and ask the user to log in themselves. Some reports say e-Jagriti has replaced e-Daakhil, but the cited page does not confirm it; follow what the site shows.
5. Choose the commission, enter party details, paste the complaint, and attach the documents in the format the site accepts.
6. The fee is paid online. Show the amount and stop; the user pays. Never enter a payment PIN or UPI PIN.
7. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
8. After filing, read out the case or diary number and offer `in-edaakhil-track`.
9. If the portal is down, shows an error or has changed its layout, do not guess: tell the user, give the linked page, and suggest trying again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: what is ready or filed. Then the case number and the next step. Say that this is not legal advice and that a lawyer can help with the drafting.

## Sources

https://e-jagriti.gov.in/
https://www.tribuneindia.com/news/india/1-50-lakh-consumer-grievances-out-of-1-62-lakh-cases-disposed-of-via-e-jagriti-portal-in-2025-mos/
