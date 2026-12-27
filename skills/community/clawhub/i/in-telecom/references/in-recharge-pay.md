---
name: in-recharge-pay
description: Prepare and complete a prepaid recharge through the operator site after your yes (recharge, UPI recharge, mobile recharge karo)
homepage: https://www.airtel.in/recharge
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "gig-workers", "parents"],
        "evidence": "https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984",
        "checked": "2026-12-19",
      },
  }
---

# Recharge via UPI with approval

## When to use

- "mera number recharge karo 299"
- "recharge my mom's phone"
- The user asks you to do this on their own logged-in machine.

## What you need

The number to recharge, the operator, and the plan or amount.
The user's own UPI app or operator login on their machine.

## Steps

1. Ask for the number, operator and amount or plan. If the plan is not chosen, offer `in-recharge-best-plan`.
2. Open the operator's recharge page: https://www.airtel.in/recharge or https://www.jio.com/recharge, as the operator requires.
3. Enter the number and choose the plan. Read back the number, plan name, price and validity from the page.
4. Show the user the exact recharge details and wait for an explicit yes. If the plan price on the page differs from what the user said, stop and ask.
5. At payment, the user pays in their own UPI app. You never enter the UPI PIN. If an OTP or captcha appears, ask the user to complete it.
6. After payment, read the confirmation and tell the user the new validity. If the payment fails or is pending, say so and tell the user to check their bank before trying again.
7. Aggregator apps such as Paytm or PhonePe are not used by this skill.
8. If the page is down, has changed, or shows a captcha or OTP, stop, say so, and ask the user to complete that part themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the number, UPI ID or payment details after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Lead with success or failure, then amount, number (last four digits) and validity.

## Sources

https://www.airtel.in/recharge
https://www.jio.com/recharge
