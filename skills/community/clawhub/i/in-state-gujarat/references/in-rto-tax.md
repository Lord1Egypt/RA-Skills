---
name: in-rto-tax
description: Explain road tax and HSRP number plate booking for Gujarat vehicles using Vahan and the transport site (HSRP number plate, road tax, RTO, vahan).
homepage: https://vahan.parivahan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["vehicle owners"],
        "evidence": "https://transport.gujarat.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Road tax and HSRP

## When to use

- "HSRP number plate book karvi che"
- "Meri gaadi ka road tax kaise bharte hain?"
- "Gujarat ma vehicle tax kevi rite bharvo?"

## What you need

The vehicle registration number, the vehicle type, and the user's login on the portal if needed.
Ask for anything missing before you start.

## Steps

1. Open https://transport.gujarat.gov.in and https://vahan.parivahan.gov.in (national). The state transport site was not fully verified, so read each page before relying on it.
2. Search the transport site for road tax and HSRP pages. If you cannot find the exact booking link, tell the user to check the official page and do not guess a URL.
3. For vehicle details use the Vahan citizen services with the registration number. Ask the user to type any captcha.
4. Read the tax status or due shown. Do not compute rates; quote only what the page states.
5. If the user wants to pay or book, show the details and wait for approval; the user completes the payment. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Say the tax or HSRP status first, then the exact next step.

## Sources

https://transport.gujarat.gov.in
https://vahan.parivahan.gov.in
