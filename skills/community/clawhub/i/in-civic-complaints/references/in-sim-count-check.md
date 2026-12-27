---
name: in-sim-count-check
description: Check how many SIMs are issued on your Aadhaar and report numbers that are not yours on the TAFCOP portal (TAFCOP, Sanchar Saathi, SIM count).
homepage: https://tafcop.sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://ddnews.gov.in/en/sanchar-saathi-crosses-30-crore-visits-over-%e2%82%b95000-crore-in-suspected-fraud-losses-prevented/",
        "checked": "2026-12-19",
      },
  }
---

# Check SIMs issued on my Aadhaar

## When to use

- "Mere naam pe kitne SIM hain"
- "Ye number mera nahi hai"
- "How many SIM cards are on my name?"

## What you need

The user's own mobile number, which receives the OTP. Ask the user to confirm they are checking their own number.

## Steps

1. Open https://tafcop.sancharsaathi.gov.in/ in the OpenClaw browser.
2. Ask the user to enter their mobile number and the captcha, then the OTP sent to it. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
3. Read the list of numbers shown, showing only the last four digits of each.
4. For each number, ask the user to mark: this is mine, not required, or not mine. Show the choices first.
5. After approval, submit the report for the numbers marked not mine or not required, and read out the request ID.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the full mobile numbers or Aadhaar; show only the last four digits back and do not save the list.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://tafcop.sancharsaathi.gov.in/
