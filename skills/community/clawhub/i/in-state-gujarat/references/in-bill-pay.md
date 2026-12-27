---
name: in-bill-pay
description: Find the due amount on a Gujarat electricity bill by consumer number and guide UPI payment (UGVCL, MGVCL, DGVCL, PGVCL, light bill, BBPS)
homepage: https://www.ugvcl.com
metadata:
  {"openclaw": {"emoji": "💡", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["households"], "evidence": "https://www.pgvcl.com", "checked": "2026-12-19"}}
---

# Electricity bill due and payment

## When to use

- "light bill baki che?"
- "Bijli ka bill kitna baki hai, consumer number 12345"
- "Pay my Gujarat electricity bill"

## What you need

The distribution company (UGVCL, MGVCL, DGVCL or PGVCL) or the district, and the consumer number from an old bill. Ask for a photo of the bill if the user does not know it.

## Steps

1. Pick the distribution company site: UGVCL https://www.ugvcl.com, MGVCL https://mgvcl.com, DGVCL https://dgvcl.com or PGVCL https://www.pgvcl.com. If unsure, ask for an old bill and read the company name.
2. Open the site in the OpenClaw browser, go to its bill view or pay-bill option and enter the consumer number. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves.
3. Read the due amount, due date and billing month as shown. Report them without change.
4. To pay, tell the user to use the site's pay option or any BBPS-enabled UPI app they trust. Fill nothing past the amount until the user says yes.
5. Never enter a UPI PIN. The user approves the payment in their own app. Afterwards ask for the receipt or confirmation SMS and note the amount and date.
6. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep no consumer number or phone number after the answer.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://www.ugvcl.com
https://mgvcl.com
https://dgvcl.com
https://www.pgvcl.com
