---
name: in-traffic-challan-check
description: Search pending traffic e-challans for a vehicle and guide payment on Parivahan (e-challan Kerala, traffic fine, challan status)
homepage: https://echallan.parivahan.gov.in
metadata: {"openclaw": {"emoji": "🚦", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-kerala", "access": "browser_login", "languages": ["ml", "en"], "users": ["gig workers", "vehicle owners"], "evidence": "https://echallan.parivahan.gov.in", "checked": "2026-12-19"}}
---

# Check and pay traffic e-challan

## When to use

- "Challan undo ennu nokku"
- "E-challan Kerala pending"
- "Meri gaadi ka challan check karo"

## What you need

The vehicle number. The portal may also ask for the last digits of the chassis or engine number, and a captcha.

## Steps

1. Open https://echallan.parivahan.gov.in in the OpenClaw browser.
2. Choose the search by vehicle number and enter the number the user gave. Ask the user to type the captcha.
3. Read each challan: number, date, offence, amount and status.
4. If there are no challans, say so and note the search date.
5. To pay, show the user the challan and amount and wait for approval. The user completes the payment and any OTP on the portal.
6. If the portal is down or changed, send the user to https://echallan.parivahan.gov.in later or to Kerala Police traffic.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the vehicle's chassis or engine number. Show only the last four digits of the registration if needed.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Malayalam or the user's language. First line: number of challans and total due. Then each challan.

## Sources

https://echallan.parivahan.gov.in
