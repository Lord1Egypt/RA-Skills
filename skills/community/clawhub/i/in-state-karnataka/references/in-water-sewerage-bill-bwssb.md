---
name: in-water-sewerage-bill-bwssb
description: Check a BWSSB water bill balance in Bengaluru and explain slab charges (BWSSB, water bill, RR number, sewerage).
homepage: https://bwssb.karnataka.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💧", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["households"],
        "evidence": "https://bwssb.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# BWSSB water bill

## When to use

- "BWSSB bill balance"
- "neeru bill yeshtu"
- "Mera BWSSB water bill kitna baaki hai?"

## What you need

The consumer or RR number. If the user has a bill photo, read the number from it.

## Steps

1. Open https://bwssb.karnataka.gov.in/ in the OpenClaw browser and find the bill lookup using the RR or consumer number.
2. Enter the number. Ask the user to type any captcha.
3. Read the bill: billing period, consumption, amount, due date and dues. Explain the slab charges only from what the bill or page shows; do not state rates from memory.
4. If the user wants to pay, show the amount and wait for a yes; the user enters their own payment details.
5. If the portal is down or has changed, say so and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://bwssb.karnataka.gov.in/
