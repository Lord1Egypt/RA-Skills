---
name: in-social-pension-status
description: Check Rajasthan old age, widow or disability pension payment status on SSP (budhapa pension, vidhwa pension, Jan Aadhaar, SSPMIS)
homepage: https://ssp.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧓", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["disabled", "elders", "widows"],
        "evidence": "https://ssp.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Social security pension status

## When to use

- "mera budhapa pension kab aayegi"
- "Check my widow pension status"
- "viklang pension ka status batao"

## What you need

The pensioner's Jan Aadhaar or ID number, or the details the beneficiary search asks for. The page has no public API, so use the browser. Ask the user for the ID; it is the user's own or a family member's with their consent.

## Steps

1. Open https://ssp.rajasthan.gov.in in the OpenClaw browser and find the beneficiary search or payment status link.
2. Choose the search type (Jan Aadhaar or ID) the page offers and enter the number the user gave. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the result: scheme name, status, last payment month and bank-account last four digits if shown. Report only what the page shows.
4. If no record is found, check the number with the user and retry once. If still not found, say the user should contact the local office or e-Mitra, and link the page. Do not name a helpline.
5. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs. Do not keep the beneficiary's name list.

## Reply

Reply in the user's language. First line: status and last payment month as the page shows. Then the next action.

## Sources

https://ssp.rajasthan.gov.in
