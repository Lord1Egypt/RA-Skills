---
name: in-mutation-status-2
description: Track the mutation (dakhil kharij, name change) status of inherited or bought property on state portals (mutation, dakhil kharij, khata transfer)
homepage: https://igrsup.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["hi", "mr", "kn", "te", "en"],
        "users": ["heirs", "nris"],
        "evidence": "https://righttoinformation.wiki/nri-property-india-illegal-sale-mutation-tenant-dispute",
        "checked": "2026-12-19",
      },
  }
---

# Mutation and name-change tracker

## When to use

- "Mutation of father's flat pending"
- "Dakhil kharij ka status?"
- "Mutation application ka status check karo"

## What you need

State, district, the application or mutation number, and the property details. Ask which state portal the user applied on. The user logs in or solves captchas themselves.

## Steps

1. Open the state portal the user applied on, for example https://igrsup.gov.in (Uttar Pradesh) or https://igrmaharashtra.gov.in (Maharashtra). For other states ask the user for the official portal or municipal site.
2. Use the portal's status or application tracking page in the OpenClaw browser. Enter the application number and the other fields the page asks for.
3. If a captcha or OTP appears, ask the user to enter it.
4. Read: application number, date, current stage, officer or office, and any objection or hearing date. If the user sends an acknowledgement slip or notice instead, read that.
5. If the status is pending, explain the stage in plain words and name the next step the page shows. Do not guess timelines.
6. If the portal is down or has changed, say so and give the official link. Mutation rules differ by state; point to the local revenue or municipal office for legal questions.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep owner names, property addresses or application numbers beyond this chat.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://igrsup.gov.in
https://igrmaharashtra.gov.in
https://righttoinformation.wiki/nri-property-india-illegal-sale-mutation-tenant-dispute
