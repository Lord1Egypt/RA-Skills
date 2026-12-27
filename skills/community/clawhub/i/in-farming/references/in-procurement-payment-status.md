---
name: in-procurement-payment-status
description: Check whether the MSP procurement payment for crop sold at a government centre was credited (dhaan ka paisa, MSP payment, eSamridhi, farmer payment)
homepage: https://esamridhi.nafedmsp.com
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "or", "te"],
        "users": ["farmers"],
        "evidence": "https://farmer.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# MSP procurement payment status

## When to use

- "Dhaan ka paisa kab aayega?"
- "MSP par bechi fasal ka payment aaya ya nahi?"
- "Has my MSP procurement payment been credited?"
- The user sends a related document, photo or screenshot.

## What you need

The user's state, crop, procurement registration number or farmer ID, and the date of sale.
For pulses and oilseeds the portal is NAFED eSamridhi; for paddy and wheat it is usually the state procurement portal.

## Steps

1. Ask which crop was sold. For pulses and oilseeds, open https://esamridhi.nafedmsp.com; for others ask the user to name the state portal and open it only if the link is on https://farmer.gov.in/.
2. With the user's own login, open the payment or procurement status page and search by registration number or farmer ID.
3. Read: quantity procured, rate, amount, payment date, and status (processed, pending, failed).
4. If the status is failed or pending, tell the user the reason shown (for example bank account mismatch) and that the procurement agency or mandi officer must fix it.
5. On a captcha or OTP, ask the user to type it. If the portal is down or has changed, say so and suggest checking the bank passbook entry and the linked page later.
6. Do not promise a payment date; report only what the portal shows.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://esamridhi.nafedmsp.com
https://farmer.gov.in/
