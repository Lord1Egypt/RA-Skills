---
name: in-refund-status-tracker
description: Find where a refund is and when it should credit for a cancelled or returned order (refund status, ARN, refund kab aayega)
homepage: https://consumerhelpline.gov.in
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "salaried", "students", "shoppers"],
        "evidence": "https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/",
        "checked": "2026-12-19",
      },
  }
---

# Where is my refund

## When to use

- "Refund kab aayega?"
- "Refund not received after 10 days"
- "Order cancel kiya, paisa kahan hai?"

## What you need

The platform and order, the cancel or return date, the refund mode shown on the order page, the ARN or refund reference if the platform gives one, and the bank or UPI SMS lines. The user is logged in to the platform in the OpenClaw browser.

## Steps

1. Open the platform's Orders page in the logged-in browser and find the order. Read the refund status, mode, amount and the date it says it will credit; copy the ARN or reference if shown.
2. Check the user's bank or UPI SMS for a credit with the same amount. A refund by card can take days longer than UPI; say to follow the time the platform states.
3. If the platform says refund initiated, tell the user to take the reference to the bank and ask for the status. Bank rules for failed transactions come from an RBI framework (2019 circular); the exact URL was not verified, so say to check the RBI website for the current text.
4. If the platform shows no refund after its stated time, offer `in-refund-delay-escalation`.
5. If a login, OTP or captcha shows, ask the user to do it; if the page changed, ask for a screenshot.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say the refund status and the expected credit date first, then what to check with the bank or what to do next.

## Sources

https://consumerhelpline.gov.in
https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/
