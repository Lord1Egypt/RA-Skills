---
name: in-keep-sim-active
description: Find the minimum recharge and timing to keep a secondary SIM from deactivating (2nd SIM, minimum recharge, validity, number recycle)
homepage: https://www.trai.gov.in
metadata:
  {
    "openclaw": { "emoji": "📶", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["dual-sim", "elders", "nris"],
        "evidence": "https://www.indiatvnews.com/technology/news/jio-airtel-add-4-lakh-users-in-july-increase-in-number-portability-requests-across-the-country-trai-data-2025-08-30-1005878",
        "checked": "2026-12-19",
      },
  }
---

# Keep a secondary SIM alive

## When to use

- "2nd SIM band na ho kya karun"
- "minimum recharge to keep number"
- The user asks you to do this on their own logged-in machine.

## What you need

The operator name and whether the SIM is prepaid.
The last recharge date or the validity end date, if the user knows it.
The user's own login to the operator site or app, only if they want you to read it for them.

## Steps

1. Ask which operator and which plan the secondary SIM is on.
2. Open the operator's public prepaid plan or validity page in the browser (for example the Jio, Airtel, Vi or BSNL prepaid plans page) and find the lowest recharge that keeps the number valid. Read the amount and the validity from the page.
3. If the user is logged in on their own machine, open the account page and read the current validity end date and balance. Do not change anything.
4. Tell the user the validity end date, and that operators can deactivate a SIM after validity and later recycle the number. The exact grace period differs by operator, so say to check the operator's policy page and TRAI at https://www.trai.gov.in for the current rule.
5. Suggest a calendar reminder a few days before validity ends. Create it only after the user says yes.
6. If the user is an NRI or abroad, point to the `in-nri-number-keep` skill.
7. If the page is down, has changed, or shows a captcha or OTP, stop, say so, and ask the user to complete that part themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the mobile number after the chat unless the user asks for a reminder.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.trai.gov.in
