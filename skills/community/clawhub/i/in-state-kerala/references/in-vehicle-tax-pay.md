---
name: in-vehicle-tax-pay
description: Check when Kerala vehicle road tax is due and guide payment on Parivahan (vehicle tax, road tax due, Vahan)
homepage: https://vahan.parivahan.gov.in
metadata: {"openclaw": {"emoji": "🧾", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-kerala", "access": "browser_login", "languages": ["ml", "en"], "users": ["shopkeepers", "vehicle owners"], "evidence": "https://www.onmanorama.com/news/kerala/2020/06/26/kerala-seeks-to-plug-loopholes-in-vehicle-registration-portal.html", "checked": "2026-12-19"}}
---

# Kerala vehicle tax due and payment

## When to use

- "Vehicle tax adakkanam"
- "Road tax due Kerala"
- "Meri gaadi ka road tax kab bharna hai?"

## What you need

The vehicle number and the chassis number, usually the last digits the page asks for.

## Steps

1. Open https://vahan.parivahan.gov.in in the OpenClaw browser. Kerala MVD information is at https://mvd.kerala.gov.in.
2. Find the vehicle tax or online tax payment service and enter the vehicle number and chassis digits the user gave.
3. Read the tax paid-upto date, the amount due and any fine shown.
4. Show the user the amount and wait for approval before the pay step.
5. On captcha or OTP, ask the user to enter it. If the portal is down or changed, send the user to https://mvd.kerala.gov.in or the RTO office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the chassis or engine number. Show only the last four digits of the vehicle number if needed.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Malayalam or the user's language. First line: paid-upto date and amount due. Then the next action.

## Sources

https://vahan.parivahan.gov.in
https://mvd.kerala.gov.in
