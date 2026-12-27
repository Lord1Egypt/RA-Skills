---
name: in-elec-solar-apply
description: Walk through PM Surya Ghar rooftop solar registration, vendor choice, DISCOM feasibility and subsidy (PM Surya Ghar, rooftop solar, surya ghar subsidy)
homepage: https://pmsuryaghar.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "☀️",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "utilities",
      "access": "browser_login",
      "languages": [
        "en",
        "hi"
      ],
      "users": [
        "households",
        "rwas"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2110283",
      "checked": "2026-12-19"
    }
  }
---

# Apply for PM Surya Ghar rooftop solar

## When to use

- "roof par solar lagana hai"
- "PM Surya Ghar apply"
- "surya ghar subsidy"

## What you need

The electricity consumer number, discom name, state, the mobile number linked to the bill, and a recent bill. If any is missing, ask for it.

## Steps

1. Open https://pmsuryaghar.gov.in and choose the apply option for rooftop solar. Registration asks for state, discom, consumer number and mobile number. Read each value back to the user before entering it.
2. The portal sends an OTP to the mobile number. Ask the user to enter it, then log in and fill the application as the portal shows it.
3. The user then picks a vendor from the empanelled list on the same portal. Use `in-elec-solar-vendor` to compare quotes.
4. After installation the portal asks for plant details, then DISCOM inspection and net metering. Use `in-elec-solar-netmeter` for those stages.
5. For the subsidy, read the slab for the user's capacity from the portal. The central subsidy is up to Rs 78,000; tell the user to confirm the exact amount for their capacity on the portal.
6. For Rajasthan, state-side steps are at https://energy.rajasthan.gov.in.
7. If a captcha or OTP appears, ask the user to enter it. If the page is down or looks different from these steps, say so, give the official link and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, account numbers or ID numbers from what the user shares. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Reply in the user's language, short, with the key fact first.
Say which stage the user is at (register, vendor, install, inspection, subsidy), then the next click or document.

## Sources

https://pmsuryaghar.gov.in
https://energy.rajasthan.gov.in
https://pib.gov.in/PressReleasePage.aspx?PRID=2110283
