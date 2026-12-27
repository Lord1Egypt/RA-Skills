---
name: in-voice-only-plan
description: Find cheap voice and SMS-only recharge plans to keep a secondary SIM or an elder's SIM active (sirf calling plan, TRAI, voice only, validity).
homepage: https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf
metadata:
  {
    "openclaw": { "emoji": "📞", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "rural", "secondary-sim"],
        "evidence": "https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Voice and SMS only plan finder

## When to use

- "sirf calling wala plan"
- "Cheapest plan to keep SIM active"
- "Mummy ke liye bina data wala sasta recharge batao"
- The user sends a screenshot of the operator's plan list.

## What you need

The operator, and whether the user wants the lowest price or the longest validity.
Optionally the circle or state.
Never ask for logins or OTPs.

## Steps

1. Explain that the TRAI release in Sources is the official reference for the rule requiring voice and SMS-only plans; say to check it for the current details.
2. Ask the operator name.
3. If the user sent a screenshot or text of plans, read it and list only voice and SMS plans: price, validity and what is included.
4. Otherwise, open the operator's public recharge or plans page in the OpenClaw browser.
   Use the operator's official site that the user names or that you reach from its own app or search result; no registered API exists for individuals.
   Read only public pages; do not sign in.
   Look for plans listed as voice and SMS only, or with no data.
5. Compare the plans by price per day of validity and report the cheapest and the longest.
6. If the page is down, has a captcha, or shows no such plan, say so.
   Tell the user to ask the operator or look in its app, and do not state prices from memory.
7. Do not recharge from this skill.
   Tell the user to recharge in their operator app or UPI app.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the mobile number or payment details.
Show the number back only as the last four digits.

## Reply

Answer in the user's language.
First line: the best plan found, with price and validity.
Then one alternative and the note "prices change, check the operator page before paying".

## Sources

https://www.trai.gov.in/sites/default/files/2025-11/PR_No.141of2025.pdf
