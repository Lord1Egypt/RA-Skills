---
name: in-block-unknown-number
description: Work out the circle and operator of an unknown phone number and handle spam calls safely (unknown call, number kiska hai, spam).
homepage: https://www.sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📞" },
    "india":
      {
        "area": "telecom",
        "access": "guide",
        "languages": ["hi", "en"],
        "users": ["everyone", "women"],
        "evidence": "https://www.business-standard.com/india-news/90-respondents-getting-pesky-calls-despite-being-in-dnd-list-localcircles-124021800429_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Unknown number prefix check

## When to use

- "ye number kiska hai"
- "unknown call kaun hai"
- "Is this 10-digit number from a bank or a scammer?"

## What you need

The phone number and what the caller said or asked.
If the user is not sure, ask for the exact words of the call or SMS.

## Steps

1. Be clear at the start: there is no public lookup that gives a caller's name. Only the number series can hint at the circle and operator, and that is not a safe proof of who is calling.
2. Look at the number: a 10-digit mobile, a number starting with +, or a short code. Say that numbers from outside India show a country code and that anyone claiming to be a bank or officer should not call from a random mobile.
3. If the call asked for money, OTP, a link or app install, say do not share anything and treat it as a likely scam.
4. To report a suspect number, point to the Chakshu option on https://www.sancharsaathi.gov.in/. If money is lost, point to the `in-fraud-call-1930` skill. Check the linked page for the current reporting steps.
5. Do not guess a name for the number.

## Privacy

Do not keep personal numbers, IDs or addresses from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: what can and cannot be known. Then advice: do not call back or share OTPs, and how to report.

## Sources

https://www.sancharsaathi.gov.in/
https://www.business-standard.com/india-news/90-respondents-getting-pesky-calls-despite-being-in-dnd-list-localcircles-124021800429_1.html
