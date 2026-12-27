---
name: in-check-all-sims-on-my-id
description: See all mobile numbers registered on your ID using TAFCOP and report unknown ones (kitne SIM mere naam pe, TAFCOP, Sanchar Saathi).
homepage: https://tafcop.sancharsaathi.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "everyone", "women"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Find SIMs in my name

## When to use

- "mere naam pe kitne SIM hain?"
- "How many SIMs are registered on my Aadhaar?"
- "Mere naam se koi aur number to nahi chal raha?"

## What you need

The user's own mobile number to log in with (the user types it and the OTP) and the user's browser on their own machine.
Never ask for the Aadhaar number.

## Steps

1. Open https://tafcop.sancharsaathi.gov.in in the OpenClaw browser.
2. Ask the user to enter their mobile number and the captcha, then to type the OTP the portal sends. Do not read the OTP from the user's messages unless they paste it for this one use.
3. Read the list of numbers shown. Show each as the last four digits only.
4. Ask the user, for each number, whether it is theirs and in use. The portal offers options to report a number as not required or not mine; tell the user what each option means and let them choose.
5. If the page is down, the captcha fails repeatedly or the layout has changed, stop and send the user to https://www.sancharsaathi.gov.in/.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the numbers after the session. Show only the last four digits of any number.

## Reply

Answer in the user's language, short, with the key fact first.
First line: how many numbers are listed. Then the last four digits of each and which ones the user marked as unknown.

## Sources

https://tafcop.sancharsaathi.gov.in
https://www.sancharsaathi.gov.in/
