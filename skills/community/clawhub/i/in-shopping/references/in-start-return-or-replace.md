---
name: in-start-return-or-replace
description: Open the return or replacement request for an order on Amazon, Flipkart, Myntra or Meesho and book pickup after your approval (return order, replace, refund).
homepage: https://www.amazon.in
metadata:
  {
    "openclaw": { "emoji": "📮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "urban-shoppers"],
        "evidence": "https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/",
        "checked": "2026-12-19",
      },
  }
---

# Start a return or replacement

## When to use

- "Is order ko return karna hai"
- "Replacement bhej do"
- "Return my Flipkart order and book a pickup"

## What you need

Which platform and which order (product name or order id).
The reason for return and, if damaged or wrong, photos.
The user must already be logged in to that platform in the OpenClaw browser, or log in themselves.

## Steps

1. Ask for the platform, the order and the choice: return for refund, or replacement.
2. Check the return window first (see `in-return-eligibility`). If it is closed, tell the user before going further.
3. Open the platform's Orders page in the OpenClaw browser: Amazon.in, Flipkart, Myntra or Meesho. If it asks to log in, let the user log in; do not type their password.
4. Find the order, then the "Return" or "Replace" option. Choose the reason the user gave and attach photos only if the user sends them.
5. Choose refund method and pickup address and slot as the user says. Read the screen to the user: item, reason, refund method, address, pickup slot.
6. Stop at the final confirm button, follow the Approval section, and only then press it.
7. Report the request or return id shown. If the option is missing, the page has changed or an error appears, stop, say what you see and give the order page link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the address, phone, payment details or order contents after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: request placed or not, with the return or request id.
Then pickup date, slot and expected refund timeline as shown on the page.
End with the next action.

## Sources

https://www.amazon.in
https://www.flipkart.com/pages/returnpolicy
https://consumerhelpline.gov.in
