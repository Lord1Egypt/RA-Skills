---
name: in-girdawari-fasal-girdawari
description: Explain girdawari and check crop entries (fasal girdawari) on Rajasthan Apna Khata (girdawari, crop survey, khasra).
homepage: https://apnakhata.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://apnakhata.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Girdawari and crop entries

## When to use

- "girdawari kaise dekhe"
- "Check the crop entry for my khasra"
- "meri fasal girdawari me galat likhi hai"

## What you need

District, tehsil, village and khasra number. Ask for what is missing.

## Steps

1. Open https://apnakhata.rajasthan.gov.in in the OpenClaw browser and find the girdawari or crop entry option if the page offers one.
2. Choose district, tehsil and village, then enter the khasra number. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the entry: season, crop, area and the name of the cultivator as shown.
4. Explain in simple words: girdawari is the patwari's record of what crop is grown on a plot. It is used for crop loan, insurance and relief.
5. If the entry looks wrong, tell the user to contact the patwari or tehsil office; do not file anything yourself.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha.

## Reply

Answer in the user's language.
First line: the crop and season recorded for the khasra. Then the area and the next action.

## Sources

https://apnakhata.rajasthan.gov.in
