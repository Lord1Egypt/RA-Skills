---
name: in-aadhaar-link-irctc
description: Link or verify Aadhaar on an IRCTC account and fix OTP failures for Tatkal (Aadhaar verify, IRCTC KYC, OTP not coming, Tatkal)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Verify Aadhaar on IRCTC

## When to use

- "Aadhaar verify nahi ho raha IRCTC pe"
- "IRCTC me Aadhaar link kaise karte hain?"
- "Aadhaar OTP nahi aa raha, Tatkal ke liye kya karu?"

## What you need

The user's IRCTC login (they sign in themselves) and the mobile number linked to their Aadhaar.
Ask which error or message the user sees on screen.

## Steps

1. Open https://www.irctc.co.in in the OpenClaw browser and ask the user to sign in. IRCTC has no public API for individuals, so use the OpenClaw browser, logged in as the user on their own machine.
2. Open the user's profile or Aadhaar KYC option from the account menu. If the menu has changed, read the menu labels and pick the one that mentions Aadhaar or KYC.
3. Ask the user for the Aadhaar number; type it only into the Aadhaar field on the IRCTC page. Do not repeat it in chat.
4. IRCTC sends an OTP to the mobile linked with Aadhaar. Ask the user to type the OTP in the page themselves, or to send it in chat for this one use.
5. If the OTP does not come: check the mobile number linked to Aadhaar, wait for the resend timer, and try once more. Do not retry in a loop. If it still fails, tell the user to update the number on the official UIDAI site or at an Aadhaar centre, and to check the IRCTC page for current help contacts.
6. If a captcha appears, ask the user to solve it. If IRCTC shows an outage or error page, stop and suggest trying later.
7. Tell the user that Aadhaar-verified accounts are needed for Tatkal booking from 1 July 2025, per PIB and the evidence link; confirm the current rule on the IRCTC site.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.
Never write the Aadhaar OTP anywhere.

## Reply

Say first whether the Aadhaar is verified or what blocked it, then the one next step. Reply in the user's language.

## Sources

https://www.irctc.co.in
https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html
