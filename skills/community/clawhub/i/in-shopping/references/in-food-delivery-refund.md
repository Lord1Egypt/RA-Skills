---
name: in-food-delivery-refund
description: Claim a refund for missing, wrong or spoiled food on Swiggy or Zomato (food delivery refund, item missing, khana kharab)
homepage: https://www.swiggy.com
metadata:
  {
    "openclaw": { "emoji": "🍱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "shoppers"],
        "evidence": "https://consumerhelpline.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Food delivery wrong order refund

## When to use

- "Zomato order me item missing hai"
- "Khana kharab tha, refund chahiye"
- "Swiggy delivered the wrong dish, get my money back"

## What you need

Which app (Swiggy or Zomato), the order, what is missing or bad, and photos of the food and the bill. The user must be logged in to the app's website in the OpenClaw browser.

## Steps

1. Ask the app, the order and the issue: missing item, wrong item, spoiled, or spilled. Ask for a clear photo of the food and the packing; the app usually asks for it.
2. Open https://www.swiggy.com or https://www.zomato.com in the logged-in browser and go to the order in the order history. Use the help or support option for that order.
3. Pick the matching issue, add the photos and a short factual note, and read the refund options offered. Do not pick credits over original payment unless the user wants it.
4. Show the user the issue text and refund type, then wait for approval before sending.
5. If the chat asks for an OTP or a captcha, ask the user to do it. If the site shows no refund option or the page has changed, ask the user to use the app and describe what they see.
6. If the app rejects or ignores the claim, offer a complaint on the National Consumer Helpline at https://consumerhelpline.gov.in and offer `in-file-nch-complaint`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say what was claimed and the refund amount and mode quoted. Then the next action, such as waiting for the response or escalating.

## Sources

https://www.swiggy.com
https://www.zomato.com
https://consumerhelpline.gov.in
