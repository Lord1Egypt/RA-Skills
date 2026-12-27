---
name: in-missing-person-lost
description: Report a lost document or mobile and learn the duplicate steps on Rajasthan Police (lost report, Aadhaar kho gaya, mobile chori).
homepage: https://police.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📱", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://police.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Lost document or mobile report

## When to use

- "mera aadhar kho gaya, kya karu"
- "File a lost mobile report in Rajasthan"
- "licence kho gaya, duplicate kaise banega"

## What you need

What was lost, when and where, the user's name and contact, and for a mobile the IMEI if known. Ask for what is missing.

## Steps

1. Open the lost report page on https://police.rajasthan.gov.in in the OpenClaw browser.
2. Choose the item type and fill the form from what the user told you: item, date, place and details. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Show the filled form to the user, then submit only after approval (see Approval). Give the user the report number and the downloadable copy if the page offers one.
4. Then explain the duplicate step for the item: Aadhaar through UIDAI, a driving licence through the transport office, a SIM through the telecom operator. Point to the official page of the issuer and say to check it for fees.
5. If the page has no lost report form, tell the user to go to the nearest police station.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha. Do not keep the IMEI after the report.

## Reply

Answer in the user's language.
First line: the report is filed with its number, or what is still needed. Then the duplicate steps.

## Sources

https://police.rajasthan.gov.in
