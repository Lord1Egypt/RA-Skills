---
name: in-traffic-challan-bengaluru
description: Check pending traffic fines in Bengaluru or Karnataka and pay with approval; flag rebate drives (challan, BTP, KA01, e-challan).
homepage: https://btp.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["vehicle owners"],
        "evidence": "https://www.deccanherald.com/opinion/editorial/new-logins-for-old-governance-4119957",
        "checked": "2026-12-19",
      },
  }
---

# Traffic challan check

## When to use

- "challan check KA01"
- "traffic fine rebate Bengaluru"
- "Meri gaadi par koi challan pending hai kya? KA01"

## What you need

The vehicle registration number. Some pages ask for the last digits of the chassis number or a challan number; ask only if the page asks.

## Steps

1. Open https://btp.gov.in in the OpenClaw browser and find the e-challan check. Karnataka One https://karnatakaone.gov.in and https://echallan.parivahan.gov.in are other options. Some of these did not respond on the last check.
2. Enter the registration number. Ask the user to type the captcha or send it in chat for this one use.
3. List each challan: number, date, offence and amount as the page shows. Do not add or guess amounts.
4. If the page mentions a rebate drive or discounted payment, tell the user the dates exactly as shown; if no dates are shown, say to check the page.
5. If the user wants to pay, show the challan list and total and wait for a yes. The user enters their own UPI or card details.
6. If the portal is down or has changed, try one of the other links and tell the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://btp.gov.in
https://karnatakaone.gov.in
https://echallan.parivahan.gov.in
