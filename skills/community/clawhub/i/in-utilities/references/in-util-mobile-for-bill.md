---
name: in-util-mobile-for-bill
description: Update the mobile number or email on an electricity, gas or PNG account so bill SMS and e-bills arrive (bill SMS nahi aata, mobile number change).
homepage: https://cx.indianoil.in
metadata:
  {
    "openclaw": { "emoji": "📱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "households"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Update mobile number on utility account

## When to use

- "Bill ka SMS nahi aata"
- "Bijli ke account mein mobile number change karna hai"
- How do I update my phone number on my gas account?

## What you need

Which utility: LPG company (Indian Oil, HP Gas, Bharat Gas), city gas company, or the electricity company.
The new mobile number or email and the consumer number. The user logs in themselves.

## Steps

1. Pick the official portal: Indian Oil https://cx.indianoil.in, HP Gas https://myhpgas.in, Bharat Gas https://my.ebharatgas.com, or the city gas company on the bill. For electricity, ask the user for the discom's website printed on the bill; do not guess it. Open the portal in the OpenClaw browser. The user logs in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Find the profile, contact details or update-mobile page.
3. Enter the new number or email. Show the user the old (last two digits only) and new value before saving (see Approval). An OTP goes to the number; the user types it.
4. If the portal does not allow the change online, say that a visit to the distributor or discom office with ID proof is needed; read the exact rule on the portal.
5. After saving, tell the user how to check: ask for a test bill SMS or e-bill next cycle.
6. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar or full phone numbers; show only the last two or four digits.

## Reply

Say whether the number was updated or what is blocking it first, then the next action.

## Sources

https://cx.indianoil.in
https://myhpgas.in
https://my.ebharatgas.com
https://www.iglonline.net
