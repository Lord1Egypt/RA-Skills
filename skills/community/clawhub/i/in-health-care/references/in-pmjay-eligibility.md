---
name: in-pmjay-eligibility
description: Check if a family is eligible for Ayushman Bharat PM-JAY using the official Am I Eligible page (Ayushman card list, ration card, mobile, name in list).
homepage: https://beneficiary.nha.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en", "bn", "mr"],
        "users": ["farmers", "low-literacy users", "poor families", "rural"],
        "evidence": "https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/",
        "checked": "2026-12-19",
      },
  }
---

# Check Ayushman Bharat eligibility

## When to use

- "kya mera naam Ayushman list me hai?"
- "Ayushman card ke liye eligible hoon?"
- "Am I eligible for Ayushman Bharat in my state?"

## What you need

The user's mobile number, and the state and either ration card number or name, as the page asks.
The user must type the OTP. Ask for the state if missing.

## Steps

1. Open https://beneficiary.nha.gov.in/ and go to "Am I Eligible".
2. Ask the user for the mobile number and enter it. The user types the OTP and captcha themselves.
3. Choose the state and the search type the page offers (mobile, ration card or name). Enter only what the user gave.
4. Read the result: whether a family is listed, the listed names and the scheme. Say clearly when no match is found.
5. If the site fails, try https://mera.pmjay.gov.in/ once; it was not reachable from our checker network, so it may fail too. If both fail, say the page is down and to try later.
6. If not listed, do not say the user is ineligible for good. Say lists differ by state and to check with the state health agency or the Ayushman help desk.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first.
Answer in the user's language, in plain words.
First line: listed or not listed.
Then the next action: get the card, or ask the help desk.

## Sources

https://beneficiary.nha.gov.in/
https://mera.pmjay.gov.in/
https://newsonair.gov.in/ab-pm-jay-achieves-historic-milestone-of-50-crore-ayushman-cards-reinforcing-indias-commitment-to-universal-health-coverage/
