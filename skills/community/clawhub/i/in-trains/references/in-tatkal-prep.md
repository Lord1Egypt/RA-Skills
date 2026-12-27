---
name: in-tatkal-prep
description: Prepare for an IRCTC Tatkal booking: passenger list, Aadhaar check, OTP and window reminder, without bots (Tatkal, Aadhaar OTP, 10 baje).
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "⏰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrant-workers", "salaried", "students"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Tatkal booking preparation

## When to use

- "kal Tatkal 10 baje, tayyar karo"
- "Help me prepare for a Tatkal booking tomorrow"
- "Tatkal ke liye passenger list ready karo"

## What you need

Train, date, class, from and to stations, passenger names, ages and genders, and the booking window time. The user must be signed in on their own machine.

## Steps

1. Ask the user to sign in at https://www.irctc.co.in themselves.
2. Check the account's Aadhaar status: per press reports, online Tatkal needs an Aadhaar-verified account (from 1 Jul 2025) and an Aadhaar-based OTP at booking (from 15 Jul 2025); counter Tatkal also needs OTP (from 1 Dec 2025). Source: https://www.business-standard.com/india-news/aadhaar-verification-mandatory-irctc-tatkal-bookings-july-2025-125061101001_1.html. Tell the user to verify current rules on IRCTC.
3. Save the passenger list in the IRCTC master list on the user's account, and check the details against their ID.
4. Offer a reminder 15 minutes before the window and a note to keep the phone with the Aadhaar-linked number nearby. Create it only after a yes.
5. Do not use bots, scripts or automation to book; that can break IRCTC terms. You only prepare; the user books by hand.
6. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the full Aadhaar number; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. A short checklist with what is ready and what is missing.

## Sources

https://www.irctc.co.in
https://www.business-standard.com/india-news/aadhaar-verification-mandatory-irctc-tatkal-bookings-july-2025-125061101001_1.html
https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html
