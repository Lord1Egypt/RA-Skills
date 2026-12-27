---
name: in-cashback-tracking
description: Track pending cashback and reward credits and note when they are due (cashback nahi aaya, Amazon Pay cashback, reward points, wallet credit)
homepage: https://consumerhelpline.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "urban shoppers"],
        "evidence": "https://consumerhelpline.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Track cashback and rewards

## When to use

- "cashback abhi tak nahi aaya"
- "where is my Amazon Pay cashback"
- "Remind me when my pending cashback is due"

## What you need

Which app or wallet, and the order or offer the cashback was promised on.
The user signs in to the wallet themselves in the browser.

## Steps

1. Open the app's own wallet, rewards or cashback page in the browser and find the entry for the order or offer.
2. Read the status (pending, credited, failed), the amount and the expected credit date. Also read the offer terms for the credit time.
3. If the date has not passed, say when to check again and offer a reminder; create it only after the user says yes.
4. If the date has passed, tell the user to use the app's own help option and point to https://consumerhelpline.gov.in/ for a complaint, and say to check the page for the steps.
5. On captcha, OTP, outage or a changed page, stop and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep wallet balances, phone numbers or card numbers. Keep only the offer and expected date for a reminder.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: cashback amount, status and expected date.
Then the next action.

## Sources

https://consumerhelpline.gov.in/
