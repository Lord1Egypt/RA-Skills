---
name: in-elec-bill-fetch
description: Fetch the current electricity bill amount and last bill by consumer number from the discom portal (mera bill kitna aaya, bill check, consumer number)
homepage: https://www.bsesdelhi.com
metadata:
  {
    "openclaw": { "emoji": "🧾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "nris", "shopkeepers"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Fetch current bill by consumer number

## When to use

- "Mera bill kitna aaya?"
- "Bill amount check karo"
- "Check the outstanding amount for my consumer number"

## What you need

The discom name or state, and the consumer number (CA number or account ID). Ask for them if missing.

## Steps

1. Pick the portal from the user's discom, for example https://www.bsesdelhi.com, https://www.tatapower-ddl.com, https://www.mahadiscom.in or https://www.tneb.in. Each discom differs; some allow guest lookup, others need login.
2. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
3. Enter the consumer number in the bill or account view. Read: outstanding amount, due date, last bill amount and date, and last payment if shown.
4. BBPS (Bharat BillPay) needs partner registration, so do not try to use it directly.
5. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: amount due and due date. Then the last bill, then offer to pay with `in-elec-pay-bill`.

## Sources

https://www.bsesdelhi.com
https://www.tatapower-ddl.com
https://www.mahadiscom.in
https://www.tneb.in
https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
