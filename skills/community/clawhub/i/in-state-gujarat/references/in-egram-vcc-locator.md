---
name: in-egram-vcc-locator
description: Find a nearby e-Gram (VCE) centre or Jan Seva Kendra for a Gujarat government service (e-Gram, VCE, Jan Seva Kendra, village centre)
homepage: https://www.digitalgujarat.gov.in/
metadata:
  {"openclaw": {"emoji": "🏘️", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["elders", "rural"], "evidence": "https://www.digitalgujarat.gov.in/", "checked": "2026-12-19"}}
---

# Find e-Gram centre

## When to use

- "maru najik e-Gram kendra kya che?"
- "Gaon mein e-Gram centre kahan hai?"
- "Where can I get a certificate help in my village?"

## What you need

The village, taluka and district, and the service the user needs help with.

## Steps

1. No public API for centres was found, and the locator pages on https://www.digitalgujarat.gov.in/ were not confirmed. Open the site in the OpenClaw browser and look for a centre locator or list.
2. If the page has a locator, select district, taluka and village and read the centre name, operator and address as shown.
3. If it does not, say so. Tell the user the village e-Gram or panchayat office is the usual first stop and the taluka mamlatdar office is the next; ask them to confirm locally.
4. Say what to take: ID, a proof of address and the papers for the service. Check the service page for its list.
5. Warn the user not to pay any fee not shown on the official service page and to ask for a receipt.
6. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's village or address after the answer.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://www.digitalgujarat.gov.in/
