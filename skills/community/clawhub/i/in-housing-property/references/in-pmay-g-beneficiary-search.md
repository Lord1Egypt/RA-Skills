---
name: in-pmay-g-beneficiary-search
description: Check whether a name is in the PMAY-Gramin beneficiary list for a village and its installment status (PMAY-G, Awaas Soft, gram panchayat list)
homepage: https://pmayg.nic.in/netiay/
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["low-literacy", "rural"],
        "evidence": "https://pmayg.nic.in",
        "checked": "2026-12-19",
      },
  }
---

# PMAY-Gramin beneficiary search

## When to use

- "Gaon mein awas ki list mein mera naam hai?"
- "PMAY-G ki kist ka status dekho"
- "Is my name in the PMAY-G list for my village?"

## What you need

The state, district, block, gram panchayat and village, the beneficiary's name, and the registration number if known.

## Steps

1. Open https://pmayg.nic.in/netiay/ in the OpenClaw browser and go to the public beneficiary reports.
2. Choose state, district, block and gram panchayat as the page asks. If the user has a registration number, use the beneficiary search by registration number.
3. Find the user's name in the list. Match name and father's or husband's name before saying yes; names repeat in villages.
4. Read the sanction status and installment lines with dates for that row.
5. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
6. If the name is not found, say so, check spelling variants with the user, and tell them to ask the gram panchayat or the block office.
7. There is no API. If the site is slow or down, say so and ask the user to try later or visit the panchayat.
8. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep names or registration numbers after the chat. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in simple Hindi or the user's language. First line: name found or not, with the installment status. Then the next step.

## Sources

https://pmayg.nic.in/netiay/
