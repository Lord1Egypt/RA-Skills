---
name: in-emitra-kiosk-locator
description: Find the nearest e-Mitra kiosk or CSC for a PIN code or village in Rajasthan (e-Mitra kendra near me, gaon ke paas e-Mitra).
homepage: https://emitra.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["rural"],
        "evidence": "https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm",
        "checked": "2026-12-19",
      },
  }
---

# Nearest e-Mitra kiosk

## When to use

- "mere gaon ke paas e-Mitra kahan hai"
- "Find an e-Mitra kiosk near PIN 302001."

## What you need

The village, tehsil, district or PIN code. Ask for the district and village if the user gives only a town.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://emitra.rajasthan.gov.in and find the kiosk locator, if it has one. The page may change or be unavailable.
2. Pick the district, block and village, or enter the PIN, and read the kiosk names and addresses listed.
3. If the locator does not work, say so, and suggest asking the gram panchayat or a nearby shop, or searching the area on OpenStreetMap as a fallback. Label that as not official.
4. Give two or three nearest options with the address as shown. Do not state a phone number or hours unless the page shows them.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's address; use the village name only for the search. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://emitra.rajasthan.gov.in
https://udaipurtimes.com/news/rajasthan-government-expands-e-mitra-service/cid14719597.htm
