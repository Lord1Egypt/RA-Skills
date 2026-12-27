---
name: in-welfare-pension-status
description: Check if a Kerala welfare pension instalment is credited or pending on the LSGD pension portal (pension status, Sevana, social security pension, DBT).
homepage: https://welfarepension.lsgkerala.gov.in
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["disabled", "elders", "widows"],
        "evidence": "https://welfarepension.lsgkerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Check welfare pension status

## When to use

- "Pension kittiyilla, status nokku"
- "Social security pension status"
- "എന്റെ പെൻഷൻ കിട്ടിയോ എന്ന് നോക്കൂ"
- The user sends a bank SMS or passbook photo and asks if the pension came.

## What you need

The pensioner ID, or the details the portal asks for in Pensioner Search.
If the user does not have the ID, ask for the name and local body shown on a pension document.
The user's own login, if the page asks for one.

## Steps

1. If the user sent an SMS or passbook photo, read the date and amount first and say what it shows.
2. Open https://welfarepension.lsgkerala.gov.in in the OpenClaw browser.
   The home page has Pensioner Search (DBT), Quick Search by pensioner ID and a muster dashboard.
3. Use Quick Search with the pensioner ID, or Pensioner Search (DBT) with the fields shown.
   Read the status and instalment details the page gives.
4. If the page asks for a login, a captcha or an OTP, ask the user to sign in or type it themselves, or send it in chat for this one use.
5. If the status shows pending, say what the page shows.
   Do not guess a reason; if mustering is mentioned, point to the `in-welfare-pension-mustering` skill.
6. If the portal is down or the page has changed, do not guess.
   Link it, and tell the user to ask the panchayat or the nearest Akshaya centre.
7. Only read and search.
   Follow the Approval section before pressing any button that submits or sends.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the pensioner ID after the answer unless the user asks.

## Reply

Reply in the user's language, Malayalam or English.
First line: credited or pending, with the month and amount if the page shows them.
Then the next action.

## Sources

https://welfarepension.lsgkerala.gov.in
