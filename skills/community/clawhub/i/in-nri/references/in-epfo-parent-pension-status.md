---
name: in-epfo-parent-pension-status
description: Check a parent's EPFO pension details and passbook, and flag a missing UAN or KYC for elderly pensioners (EPS pension, UAN, passbook, EPFO, pension status).
homepage: https://passbook.epfindia.gov.in
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["elders", "parents"],
        "evidence": "https://www.epfindia.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# EPS pension and passbook check

## When to use

- "Papa ka EPS pension status"
- "Pension kab aayegi?"
- "Papa ki EPF passbook dekhni hai"

## What you need

The parent's UAN and which login method works for them. Ask the user to log in themselves with the UAN, password, captcha and OTP, and to have the parent's phone ready.

## Steps

1. Open https://passbook.epfindia.gov.in in the OpenClaw browser. Let the user sign in.
2. Open the passbook, choose the member id, and read the latest contributions, the balance and the last entry date.
3. Check the profile for a linked mobile, bank account and Aadhaar. Flag any item that shows as missing or not verified. Do not change it.
4. For pension payment questions, read what the portal shows, and explain that the pension is paid by the PPO-linked bank and that the EPFO office handles problems. Link https://www.epfindia.gov.in and tell the user to find the pension page and helpline there.
5. If the user wants a KYC update, read the steps on the portal and describe them; follow the Approval section before any submit.
6. On a captcha, OTP, lockout or a changed page, stop and ask the user to retry later or check the EPFO home page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the UAN, passwords, bank account numbers or OTPs; show only the last four digits.

## Reply

Reply in the user's language. First line: pension or balance status and last entry date. Then any missing KYC item and the next step.

## Sources

https://passbook.epfindia.gov.in
https://www.epfindia.gov.in
