---
name: in-aarogya-karnataka-card
description: Check Ayushman Bharat-Arogya Karnataka card eligibility, network hospitals and package cover (AB-ArK, Arogya Karnataka, PMJAY, Ayushman card)
homepage: https://sast.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["elders", "poor", "families"],
        "evidence": "https://sast.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Arogya Karnataka card help

## When to use

- "Arogya Karnataka card"
- "Ayushman Bharat Karnataka hospital list"
- "Nanna Arogya Karnataka card ide ennu nodbeku"

## What you need

The patient's name and ration card or Aadhaar last four digits if the user chooses to share them, plus the hospital or treatment name. Ask for what is missing. The user must be able to log in themselves.

## Steps

1. Open https://sast.karnataka.gov.in in the OpenClaw browser and find the Arogya Karnataka (AB-ArK) service link. Open https://pmjay.gov.in as the national page.
2. The entry notes there is no public API for eligibility, so eligibility is checked only on the official portal pages by the user's own login or at a registered hospital.
3. Ask the user to log in. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
4. Read the eligibility result, the listed network hospitals for the user's district and the package or treatment the user asked about.
5. If the portal does not show the package, say so and tell the user to ask the hospital's Arogya Mitra desk or check the linked official page. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep personal numbers from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://sast.karnataka.gov.in
https://pmjay.gov.in
