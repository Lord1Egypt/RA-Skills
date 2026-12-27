---
name: in-booking-failed-money-deducted
description: Check a failed IRCTC booking where money was deducted, the refund timeline and how to complain (payment failed, refund, ticket not booked)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Money deducted, ticket not booked

## When to use

- "paise kat gaye ticket nahi bani"
- "IRCTC payment failed but amount debited"
- "Refund kab aayega?"

## What you need

The date and time of the payment, amount, last four digits of the bank account or card, and the SMS or email from the bank.
The user's IRCTC login to check history.

## Steps

1. Open https://www.irctc.co.in in the OpenClaw browser and ask the user to sign in. IRCTC has no public API for individuals, so use the OpenClaw browser, logged in as the user on their own machine.
2. Open the booked ticket history in the user's account and check whether a ticket was booked for that attempt. If a ticket exists, read its PNR and stop: the money was not lost.
3. If there is no ticket, look for the transaction or failed transaction page in the account menu. Note the transaction ID and status.
4. Tell the user that for a failed booking IRCTC normally refunds to the source account automatically. The timeline is on the IRCTC site and the bank's side; do not state the number of days yourself. Check the IRCTC refund and FAQ page and the bank's own rule.
5. If the refund is not received after the stated time, help draft a complaint with: transaction ID, date, amount, bank reference. Complaints can go to https://railmadad.indianrailways.gov.in; use `in-lodge-railmadad` to file.
6. If the IRCTC site is down or the history page does not load, say so and ask the user to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: ticket booked or not, and the refund status. Then the next action with the date to check again.

## Sources

https://www.irctc.co.in
https://railmadad.indianrailways.gov.in
https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html
