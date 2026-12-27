---
name: in-elec-pay-bill
description: Pay an electricity bill by UPI or card on the discom site after your approval and give the receipt, also for a relative's bill (bijli bill bharna, NRI)
homepage: https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["gig workers", "households", "shopkeepers"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Pay electricity bill

## When to use

- "Bijli bill bharna hai"
- "Pay electricity bill"
- "Pay my parents' bill from abroad using their consumer number"

## What you need

The discom and consumer number, and the user's choice of UPI or card.

## Steps

1. Use `in-elec-bill-fetch` to read the amount due, or read it from the bill the user sends.
2. Open the discom's pay-bill page or the user's UPI app page in the OpenClaw browser.
3. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat. For a relative's bill, the consumer number is enough on most pay pages.
4. Enter the consumer number and confirm the name and amount shown match the bill.
5. Stop for approval. The user completes the UPI or card step on their own device.
6. Afterwards, read the receipt and payment reference. BBPS direct integration needs registration, so do not use it.
7. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store card numbers, UPI IDs or PINs in memory or files; show only the last four digits back.
Keep the receipt reference only if the user agrees.

## Reply

Answer in the user's language, short.
First line: paid or not paid, amount, and receipt reference. Then the due date of the next bill if known.

## Sources

https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
