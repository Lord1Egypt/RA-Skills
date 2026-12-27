---
name: in-pmay-apply-status
description: Track a PMAY-Urban or PMAY-Gramin application, sanction and installment status (Awas Yojana, PMAY kist, Awaas Soft, assessment ID)
homepage: https://pmayg.nic.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["rural", "urban-poor", "women"],
        "evidence": "https://pmay-urban.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# PMAY application status

## When to use

- "PMAY ki kist kab aayegi"
- "Awas yojana ka status batao"
- "Track my PMAY-Urban application with assessment ID"

## What you need

For PMAY-U: the assessment ID or the Aadhaar-linked details the page asks for. For PMAY-G: the registration number.
Ask which scheme applies (city or village).

## Steps

1. Urban: open https://pmay-urban.gov.in in the OpenClaw browser and use Track Assessment Status. Enter the assessment ID or the fields the page asks for.
2. Rural: open https://pmayg.nic.in (Awaas Soft) and look up the beneficiary by registration number.
3. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
4. Read the status, the sanction details and the installment lines the page shows, with dates. Copy only what appears.
5. If nothing is found, check the number once, then say the record may not be on the portal and to ask the gram panchayat, block or the urban local body office.
6. There is no open API; do not try other sites.
7. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep assessment or registration numbers beyond this chat. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: status and last installment date. Then the next step, for example who to ask if an installment is pending.

## Sources

https://pmay-urban.gov.in
https://pmayg.nic.in
