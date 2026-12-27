---
name: in-echallan-pay
description: Guide payment of a Gujarat e-challan through UPI or BBPS and keep the receipt (challan bharvo, e-challan pay, GPay, PhonePe, BHIM)
homepage: https://echallan.parivahan.gov.in
metadata:
  {"openclaw": {"emoji": "🚦", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["vehicle owners"], "evidence": "https://ianslive.in/gujarats-traffic-e-challan-system-sees-digital-leap-as-bbps-payments-cross-rs-18-lakh--20251126182502", "checked": "2026-12-19"}}
---

# Pay e-challan via BBPS

## When to use

- "challan bharvo che"
- "Challan kaise bharun?"
- "Pay my traffic challan with UPI"

## What you need

The challan number or the vehicle number, and a UPI app the user trusts. Confirm the challan is real and theirs first.

## Steps

1. Find the challan with `in-echallan-check` if the user has only a vehicle number. Confirm number, offence and amount with the user.
2. Offer two routes: the national page https://echallan.parivahan.gov.in, or BBPS in GPay, PhonePe, BHIM or YONO for Gujarat State Traffic Branch challans.
3. On the national page, open the pay option, enter the challan or vehicle number and the captcha the user types. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves.
4. Check the amount on the screen against the challan. If it differs, stop and tell the user.
5. The user pays in their own app and approves with their own PIN. You never handle the PIN.
6. After payment, ask for the receipt or confirmation SMS and note the amount, date and transaction ID, then say it may take a while to show as paid. Offer a re-check.
7. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep no vehicle number, UPI ID or transaction detail after the answer.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://echallan.parivahan.gov.in
