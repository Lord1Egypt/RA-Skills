---
name: in-scheme-benefit-missing
description: Find why a PM-Kisan, scholarship, pension or DBT payment did not arrive and file a grievance (PM Kisan, scholarship, Aadhaar seeding, DBT).
homepage: https://scholarships.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "mr", "te"],
        "users": ["farmers", "rural citizens", "students"],
        "evidence": "https://pmkisan.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Scheme payment not received

## When to use

- "PM Kisan ka paisa nahi aaya"
- "Scholarship kyon nahi aayi"
- "My DBT payment is not credited"

## What you need

Which scheme, the registration or application number, the mobile number used, and the months missed. Ask for any missing item.

## Steps

1. For PM-Kisan, open https://pmkisan.gov.in/ in the OpenClaw browser and use the beneficiary status option with the registration number or mobile. For scholarships, use https://scholarships.gov.in/ . Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
2. Read the status and any reason shown: e-KYC pending, bank or Aadhaar mismatch, land seeding, rejected or in process.
3. For a bank-link problem, tell the user to check the Aadhaar and bank mapping at https://resident.uidai.gov.in/bank-mapping (OTP login by the user) and to ask the bank branch to fix a wrong link.
4. Explain what to fix first. If it is fixed and payment is still missing, use the grievance or helpdesk option on that scheme's site, with the approved text.
5. Submit after approval and read out the grievance number.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://pmkisan.gov.in/
https://scholarships.gov.in/
https://resident.uidai.gov.in/bank-mapping
