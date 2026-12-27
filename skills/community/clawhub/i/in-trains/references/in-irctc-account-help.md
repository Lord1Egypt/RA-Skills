---
name: in-irctc-account-help
description: Help with an IRCTC account: registration, Aadhaar KYC, password reset and master list of passengers (IRCTC register, forgot password, master list)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🔐", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "first-time users", "rural"],
        "evidence": "https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html",
        "checked": "2026-12-19",
      },
  }
---

# IRCTC account help

## When to use

- "IRCTC account kaise banaye"
- "password bhool gaya"
- "Master list me family ke naam jodne hain"

## What you need

What the user needs (new account, password reset, KYC, master list). Their mobile number and email on the account.

## Steps

1. Open https://www.irctc.co.in in the OpenClaw browser. IRCTC has no public API for individuals, so use the OpenClaw browser, logged in as the user on their own machine.
2. New account: open Register, read the fields the form asks for (user ID, password, name, mobile, email). Help the user choose a user ID and password; the user types the password themselves.
3. Password reset: use the Forgot Password option on the login page. The user enters the user ID and the OTP sent to the registered mobile or email.
4. Aadhaar KYC: use the account profile; see `in-aadhaar-link-irctc` for the OTP steps.
5. Master list: after sign-in, open the master list under My Profile or the account menu, add each passenger's name, age and gender as the user says. Do not add anyone the user did not name.
6. Ask the user to type OTPs and captchas. If the page is down, tell the user to try later; if a form has changed, read the labels and ask before filling.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.
Never store passwords.

## Reply

First line: done or the step that blocked. Then the next action in one line.

## Sources

https://www.irctc.co.in
https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html
