---
name: in-anna-bhagya-entitlement
description: Check a family's monthly Anna Bhagya rice entitlement and whether the money was paid, using the Ahara Karnataka site (Anna Bhagya, ration card, DBT, BPL)
homepage: https://ahara.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🍚", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["bpl", "households"],
        "evidence": "https://thesouthfirst.com/karnataka/beneficiaries-praise-five-guarantee-schemes-of-karnataka-congress-but-implementation-falls-short/",
        "checked": "2026-12-19",
      },
  }
---

# Anna Bhagya entitlement and payment

## When to use

- "Anna Bhagya hana bandilla"
- "Anna Bhagya money not received"
- "Anna Bhagya ka paisa nahi aaya"

## What you need

The ration card number (use only the last four digits in replies) and the month. Ask for them if missing.

## Steps

1. Open https://ahara.karnataka.gov.in and look for the ration card or beneficiary status links for the user's district.
2. The entry says no DBT status page was found on the home page and there is no API, so say clearly that payment status may not be visible there.
3. If a status page loads, ask the user to enter their ration card number; read entitlement (kg and card type) and any payment line. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
4. If the money is not shown, explain the usual checks: the ration card is linked to a bank account and Aadhaar, and the account is active. Tell the user to confirm with the local food office or the helpline on the Ahara page.
5. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep personal numbers from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://ahara.karnataka.gov.in
