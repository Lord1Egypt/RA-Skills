---
name: in-recharge-for-family
description: Track plan validity of family numbers and remind before expiry (recharge reminder, parents SIM, plan kab khatam, validity)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "👪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families", "parents"],
        "evidence": "https://www.indiatvnews.com/technology/news/jio-airtel-add-4-lakh-users-in-july-increase-in-number-portability-requests-across-the-country-trai-data-2025-08-30-1005878",
        "checked": "2026-12-19",
      },
  }
---

# Recharge reminders for family numbers

## When to use

- "maa ka plan kab khatam hoga"
- "remind me before dad's SIM expires"
- The user asks you to do this on their own logged-in machine.

## What you need

The operator and number of each family member to track.
The user's login to the operator app or site, on the user's own machine, for each number.

## Steps

1. Ask for each family member's operator and number, and which ones the user wants tracked.
2. For each number, open the operator's selfcare page in the browser, with the user logged in on their own machine, and read the current plan and validity end date. If the user is not logged in, ask them to log in themselves.
3. Make a short list: person, operator, last four digits of the number, validity end date.
4. Offer a reminder a few days before each end date. Create reminders only after the user says yes.
5. When a plan ends soon, offer to compare plans with `in-recharge-best-plan` or pay with `in-recharge-pay`.
6. If the page is down, has changed, or shows a captcha or OTP, stop, say so, and ask the user to complete that part themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep full phone numbers; keep only the last four digits and the end date, and only if the user agrees to reminders.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Lead with the soonest end date.

## Sources

https://www.trai.gov.in
