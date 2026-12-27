---
name: in-elder-bill-autopay-setup
description: Set up and watch BBPS autopay for parents' electricity, gas and DTH bills and alert the child before due dates (BBPS, autopay, electricity bill, bijli bill).
homepage: https://www.bharatbillpay.com
metadata:
  {
    "openclaw": { "emoji": "💡", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["elders", "nris", "parents"],
        "evidence": "https://www.npci.org.in/what-we-do/bharat-billpay/product-overview",
        "checked": "2026-12-19",
      },
  }
---

# Parents' bills autopay and due-date alerts

## When to use

- "Alert me before papa's electricity bill due"
- "Maa-baap ke bill ka dhyan rakho"
- "Bijli bill autopay lagana hai"

## What you need

The biller (electricity board, gas, DTH), the consumer number, which bank or app the parent uses, and which phone number should get alerts. Ask the user to log in to the bank app or portal themselves.

## Steps

1. Ask for the biller and the bank or app. Explain that BBPS bills can be paid and set to autopay from many bank apps, and from https://www.bharatbillpay.com the BBPS site. NPCI describes the product at https://www.npci.org.in/what-we-do/bharat-billpay/product-overview.
2. In the OpenClaw browser, open the bank's or biller's site that the user names. Let the user sign in, then find the bill or autopay section.
3. Read the saved bills, due dates and any autopay mandate. Tell the user clearly if a bill has no mandate.
4. If the user wants autopay, read out the biller, consumer number (last four digits), maximum amount and start date. Do not enter anything until the Approval section is met. The mandate confirmation is done by the parent in the bank app.
5. Create alerts only after the user says yes: for example three days before each due date. Ask the user for the reminder channel.
6. If the biller is not on BBPS, or a page is down, say so and send the user to the biller's own site.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store consumer numbers, bank account numbers or OTPs; show only the last four digits. Keep only the biller name and due date if the user agrees to alerts.

## Reply

Reply in the user's language. First line: the next due date and amount, or "autopay is set". Then the next action.

## Sources

https://www.bharatbillpay.com
https://www.npci.org.in/what-we-do/bharat-billpay/product-overview
