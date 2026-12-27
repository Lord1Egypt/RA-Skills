---
name: in-food-on-train
description: Order a meal to your train seat via IRCTC e-catering by PNR, you confirm the payment (food on train, e-catering, order khana, meal delivery)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🍱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families", "travellers"],
        "evidence": "https://www.ecatering.irctc.co.in",
        "checked": "2026-12-19",
      },
  }
---

# Order food on a train by PNR

## When to use

- "Nagpur pe khana mangwana hai, PNR ye hai"
- "Order a veg thali at the next station"
- "Train me khana order karna hai"

## What you need

The PNR, the station where the user wants the food, veg or non-veg, and the budget. The user's mobile number for any OTP.

## Steps

1. Open https://www.ecatering.irctc.co.in in the OpenClaw browser. IRCTC has no public API for individuals; drive the user's own browser. The RailOne app also offers e-catering, which the user can use on their phone.
2. Enter the PNR and let the page show the train's stations that have delivery. Choose the station the user named. If the station is not offered, say so and list the stations that are.
3. Show the restaurants and menu with prices as the page shows. Pick items only from what the user said. Ask before adding anything.
4. Fill the delivery details the page asks for: coach, seat and mobile number, as read from the user.
5. Stop at the order summary: show items, total, station and delivery time. Wait for the yes. The user makes the payment, or chooses cash on delivery if the page offers it.
6. If an OTP or captcha appears, ask the user. If the page is down or the station is not served, say so.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: order ready for your OK, with station, items and total. After placing: the order number and expected time.

## Sources

https://www.ecatering.irctc.co.in
https://www.irctc.co.in
