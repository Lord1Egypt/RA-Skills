---
name: in-water-sewer-bill
description: Check and pay a municipal water or sewerage bill and explain meter charges (paani ka bill, jal board, BWSSB, water bill, sewer charges, meter reading).
homepage: https://delhijalboard.delhi.gov.in
metadata:
  {
    "openclaw": { "emoji": "💧", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["homeowners", "tenants"],
        "evidence": "https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/",
        "checked": "2026-12-19",
      },
  }
---

# Water and sewer bill

## When to use

- "paani ka bill check karo"
- "Mera Jal Board ka bill kitna aaya hai aur due date kya hai?"
- "Check my BWSSB water bill and explain the meter charges"

## What you need

- The city or water utility (for example Delhi Jal Board or BWSSB Bengaluru). Ask if missing.
- The consumer or K number (RR number for BWSSB) from an old bill, or a photo or PDF of the latest bill.
- The user to be logged in on the utility site in the OpenClaw browser, if the site needs it.

## Steps

1. If the user sends a bill (PDF, photo, SMS), read it first: consumer number, billing period, previous and current meter reading, units used, water charge, sewer charge, other charges, arrears, total, due date.
2. For a live check, open the utility site the user's city uses:
   - Delhi: https://delhijalboard.delhi.gov.in
   - Bengaluru: https://bwssb.karnataka.gov.in
   For any other city, ask the user for the municipal site, or search for the city's official water or municipal corporation site and confirm it is a .gov.in or .nic.in page.
3. Find the bill view or bill payment page on the site. Enter the consumer number as the user gave it. Read the amount due, due date and any arrears.
4. If the page asks for a captcha or OTP, ask the user to type it in the browser themselves.
5. Explain the meter charges: compare current and previous reading, units used, and how the charge lines add up on the bill. If a reading looks too high, or the meter is shown as stuck or not read, say so and point to the utility's complaint page. Do not state tariff rates unless they are printed on the bill or the official page.
6. To pay, take the user to the payment page, show the amount and the consumer number, and follow the Approval rule. The user completes the payment in their own bank or UPI app.
7. If the site is down, has changed, or shows no record, stop. Say to try later or check the official page, and ask the user to send the paper bill instead.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the consumer number, login details or payment details after the task.

## Reply

Reply in the user's language, short.
First line: amount due and due date.
Then the units used and the main charge lines.
End with the next action, for example "Want me to open the payment page?".

## Sources

https://delhijalboard.delhi.gov.in
https://bwssb.karnataka.gov.in
https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/
