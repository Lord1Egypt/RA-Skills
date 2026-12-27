---
name: in-lpg-subsidy-status
description: Check if the PMUY Rs 300 or other LPG subsidy was credited cylinder by cylinder on the gas company portal (subsidy status, PAHAL, DBTL, Ujjwala).
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "pmuy", "rural"],
        "evidence": "https://www.pmindia.gov.in/en/news_updates/cabinet-approves-continuation-of-targeted-subsidy-for-pradhan-mantri-ujjwala-yojana-consumers-for-2025-26-at-rs-12000-crore/",
        "checked": "2026-12-19",
      },
  }
---

# Check LPG subsidy credit

## When to use

- "Mera gas subsidy nahi aaya"
- "Subsidy kab milegi, PAHAL subsidy status dikhao"
- Was my LPG subsidy credited for the last cylinder?

## What you need

Which gas company the user has: Indian Oil, HP Gas or Bharat Gas.
The user must be able to log in to their own account on that portal. Their bank SMS can be used instead if they cannot log in.

## Steps

1. Pick the portal: Indian Oil https://cx.indianoil.in, HP Gas https://myhpgas.in, Bharat Gas https://my.ebharatgas.com. Open the portal in the OpenClaw browser. The user logs in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Open the booking or refill history and the subsidy or DBTL section. For each recent cylinder, read the date, amount and the subsidy amount transferred, if shown.
3. If a portal asks to choose a state or distributor, use the user's own details. Do not change any setting.
4. If a cylinder shows no subsidy, compare with the user's bank SMS, then explain the likely reasons: bank not seeded, KYC pending or the refill cap. Offer in-lpg-subsidy-missing for a fix.
5. If the user is not logged in or the portal does not show subsidy, ask them to send the bank SMS or passbook lines and read those.
6. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep portal passwords, consumer numbers or bank details.
Show only the last four digits of any number.

## Reply

Say credited or not credited for the latest cylinder first, with the amount and date, then the next action.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.pmindia.gov.in/en/news_updates/cabinet-approves-continuation-of-targeted-subsidy-for-pradhan-mantri-ujjwala-yojana-consumers-for-2025-26-at-rs-12000-crore/
