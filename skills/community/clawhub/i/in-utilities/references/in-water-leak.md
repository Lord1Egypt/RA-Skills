---
name: in-water-leak
description: Check if a water meter runs with no use and file a leak or meter complaint on the utility portal (water meter chal raha, leak, jal board complaint).
homepage: https://delhijalboard.delhi.gov.in
metadata:
  {
    "openclaw": { "emoji": "💦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Leak and meter complaint

## When to use

- "Water meter chal raha hai bina use ke"
- "Paani ka meter tez chal raha hai, complaint karni hai"
- My water meter keeps running when no tap is on.

## What you need

The city and water utility, the consumer number, and a photo or video of the meter.
The user logs in to the portal themselves.

## Steps

1. Ask the user to close every tap and appliance, take a meter photo, wait an hour with no use, and take another. Compare the readings.
2. If the reading moved, say a leak or meter fault is likely. A leak after the meter is the user's; before it, the utility's.
3. Open the utility's complaint page: Delhi Jal Board https://delhijalboard.delhi.gov.in, BWSSB https://bwssb.karnataka.gov.in, Hyderabad Water https://www.hyderabadwater.gov.in. For other cities, ask the user for the site on the bill. Open the portal in the OpenClaw browser. The user logs in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
4. Fill the complaint form: consumer number, address, a description with the two readings and times, and the photos. Stop before submitting (see Approval).
5. After submitting, note the complaint number and tell the user how to track it on the same portal.
6. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep consumer numbers or addresses; show only last four digits.

## Reply

Say leak likely or not first, then the readings, then the complaint step.

## Sources

https://delhijalboard.delhi.gov.in
https://bwssb.karnataka.gov.in
https://www.hyderabadwater.gov.in
