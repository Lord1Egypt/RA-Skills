---
name: in-rc-road-tax
description: Show lifetime or annual road tax status and guide state road tax payment on Vahan (road tax, motor vehicle tax, tax pay Vahan)
homepage: https://vahan.parivahan.gov.in/vahanservice/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["owners", "truckers"],
        "evidence": "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml",
        "checked": "2026-12-19",
      },
  }
---

# Road tax due and payment

## When to use

- "road tax kitna lagega"
- "tax pay Vahan"

## What you need

Vehicle number and state, and the owner's Vahan login. For a new payment, the vehicle's class, price and registration details.
If something is missing, ask for it before starting.

## Steps

1. Confirm the vehicle number and state. Road tax is set by each state.
2. Open the Vahan page https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml and find the tax payment or tax status service. Read the paid-up-to date and any amount due as shown.
3. Do not calculate tax yourself. Quote only the amount the portal shows and say it is for the user to confirm.
4. If the user wants to pay, fill the vehicle details and stop at the payment page. The user makes the payment.
5. If the portal does not support the state, link the state transport department site and say to check it.
6. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
7. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.
8. If the portal is down, shows an error or a page that does not match these steps, do not guess. Tell the user, give the linked official page, and suggest trying again later or visiting the RTO.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.


## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
https://vahan.parivahan.gov.in/vahanservice/
