---
name: in-electricity-pay-bill
description: Fetch a Mahavitaran bill by consumer number and open the payment page with approval (MSEDCL bill pay, bill bharaa, light bill payment)
homepage: https://wss.mahadiscom.in/wss
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households"],
        "evidence": "https://www.consumercomplaints.in/bycompany/mahavitaran-a231613.html",
        "checked": "2026-12-19",
      },
  }
---

# Pay Mahavitaran bill

## When to use

- "bill bharaa 170012345678"
- The user sends a related document, photo or SMS and asks what to do next.

## What you need

The consumer number as shown on the bill. Ask for it if missing.

## Steps

1. Open https://wss.mahadiscom.in/wss and use the quick pay or bill view option with the consumer number.
2. Read the name, billing month, amount and due date and show them to the user. Check the name matches what the user expects.
3. If there is a prompt discount or late fee on the page, report it as shown.
4. Ask for approval, then open the payment page. The user pays and enters any PIN, OTP or captcha themselves.
5. After payment, ask the user to send the receipt and read the receipt number and date back.
6. If the portal is down or the amount looks wrong, stop and say so.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep ID numbers, mobile numbers or consumer details beyond this task unless the user agrees.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Marathi, Hindi or English).
First line: the key fact (status, amount, due date or what is needed). Then the next action in short steps.

## Sources

https://wss.mahadiscom.in/wss
https://www.mahadiscom.in/msedcl_mobile_app/
https://www.consumercomplaints.in/bycompany/mahavitaran-a231613.html
