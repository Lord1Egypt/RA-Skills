---
name: in-water-bill-pay
description: Fetch the outstanding amount on a city water utility portal and pay the bill after your approval (jal board bill, paani bill, water tax payment).
homepage: https://delhijalboard.delhi.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Pay water bill

## When to use

- "Jal board ka bill bharo"
- "Paani ka bill kitna baaki hai?"
- Pay my water bill.

## What you need

The city and utility, and the consumer number from the bill or the user's login.
The user logs in themselves.

## Steps

1. Pick the portal: Delhi Jal Board https://delhijalboard.delhi.gov.in, BWSSB https://bwssb.karnataka.gov.in, Hyderabad Water https://www.hyderabadwater.gov.in. For any other city, ask the user for the site printed on the bill; do not guess one. Open the portal in the OpenClaw browser. The user logs in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Open the bill view or pay-bill page and enter the consumer number. Read: amount due, due date, arrears and bill period.
3. Show the amount to the user. If the user wants to pay, go to the payment page and show the payee and amount (see Approval).
4. The user completes payment in their own UPI or bank app. Read the receipt or status afterwards and tell the user.
5. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers, card or UPI details; show only last four digits.

## Reply

Say the amount due and due date first, then the payment step.

## Sources

https://delhijalboard.delhi.gov.in
https://bwssb.karnataka.gov.in
https://www.hyderabadwater.gov.in
https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
