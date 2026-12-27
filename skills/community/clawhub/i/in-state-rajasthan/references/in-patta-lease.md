---
name: in-patta-lease
description: Check or apply for an urban patta on Rajasthan UDH Online and track the application (patta banwana, lease deed, UDH, nagar nigam, nagar palika)
homepage: https://udhonline.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households"],
        "evidence": "https://udhonline.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Urban patta (lease deed) status

## When to use

- "patta banwana hai, kya process hai?"
- "Mere patta application ka status batao"
- "How do I apply for an urban patta in Rajasthan?"

## What you need

The user's city or town, the application number if one exists, and the user's own login on the UDH Online portal.
If the user has no application yet, ask whether the plot is in a municipal area and what document they hold (allotment letter, sale deed or old patta).

## Steps

1. Open https://udhonline.rajasthan.gov.in in the OpenClaw browser and ask the user to log in themselves.
2. For status: find the application tracking or status link on the home page or after login, enter the application number, and read the stage and any remark.
3. For a new application: find the patta or lease service in the service list, read the required document list on that page, and tell the user what to collect first.
4. Fill only fields the user has given you; leave anything unknown blank and ask.
5. Note any objection, pending payment or missing document shown, word for word.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: application stage or the next document needed. Then what the user should do and where.

## Sources

https://udhonline.rajasthan.gov.in
