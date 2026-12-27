---
name: in-sso-id-help
description: Walk through creating, recovering or linking a Rajasthan SSO ID and fixing login errors (SSO ID password bhool gaya, Jan Aadhaar, OTP)
homepage: https://sso.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔑", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "low-literacy users", "students"],
        "evidence": "https://www.indiafilings.com/learn/rajasthan-sso/",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan SSO ID help

## When to use

- "mera SSO ID password bhool gaya"
- "SSO ID kaise banaye"
- "SSO login me OTP nahi aa raha"

## What you need

What the user wants: create an ID, recover a forgotten password or ID, link Jan Aadhaar, or fix an error. Ask for the exact error text or a screenshot. Never ask for the password.

## Steps

1. Open https://sso.rajasthan.gov.in and read the login page options (OTP, Jan Aadhaar, registration, forgot password). Menus change, so read what is shown.
2. For a new ID, follow the registration link and tell the user each field the form asks for. Let the user type any mobile number, OTP and password themselves.
3. For recovery, use the forgot-password or forgot-ID option on the page and walk the user through each prompt.
4. If no OTP arrives, ask the user to check the registered mobile number, wait a short time and request once more. Do not press resend repeatedly.
5. For other errors, read the message shown and explain it. If it is unclear, say to contact the e-Mitra kiosk or the department of the service the user is trying to reach. If a captcha or OTP appears, stop and ask the user to type it themselves.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs.

## Reply

Reply in the user's language, short and simple. Give numbered steps the user can do on their phone.

## Sources

https://sso.rajasthan.gov.in
https://www.indiafilings.com/learn/rajasthan-sso/
