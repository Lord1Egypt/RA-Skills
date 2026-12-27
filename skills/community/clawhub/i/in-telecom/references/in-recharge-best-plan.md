---
name: in-recharge-best-plan
description: Compare prepaid plans from Jio, Airtel, Vi and BSNL and pick the cheapest that fits (recharge plan, best plan, 84 din, 2GB/day)
homepage: https://www.airtel.in/prepaid-recharge
metadata:
  {
    "openclaw": { "emoji": "💡", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "te", "mr"],
        "users": ["everyone", "salaried", "students"],
        "evidence": "https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984",
        "checked": "2026-12-19",
      },
  }
---

# Best recharge plan for my usage, compared across operators

## When to use

- "sabse sasta 84 din ka plan"
- "best plan for 2GB/day under 400"
- The user asks you to do this on their own logged-in machine.

## What you need

The monthly data need, calling need, validity wanted and the budget.
The user's current operator and circle.
Any need for OTT or 5G.

## Steps

1. Ask for the needs above. If the user gives only a budget, ask for data per day and validity.
2. Open the public prepaid plan pages: https://www.jio.com/selfcare/plans/mobile/prepaid-plans-list/ , https://www.airtel.in/prepaid-recharge , https://www.myvi.in/prepaid/online-recharge-plans and https://bsnl.co.in . Read plan price, data, calls and validity from each page.
3. Pick the plans that fit and compare them by price per day. Show a short table: operator, price, data, validity, extras.
4. Note that plans, prices and offers can differ by circle and by login. Say that the page was read without login.
5. For TRAI tariff reports link https://www.trai.gov.in.
6. Do not recharge. If the user wants to pay, use `in-recharge-pay`.
7. If a page is down, changed, or needs a captcha, say which operator could not be read and compare the rest.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's number after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Lead with the best-fit plan and its price per day.

## Sources

https://www.jio.com/selfcare/plans/mobile/prepaid-plans-list/
https://www.airtel.in/prepaid-recharge
https://www.myvi.in/prepaid/online-recharge-plans
https://bsnl.co.in
https://www.trai.gov.in
