---
name: in-fir-status-3
description: Download an FIR copy and check investigation status on Rajasthan Police (FIR copy, FIR search, thana, police station).
homepage: https://police.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "👮", "requires": { "config": ["browser.enabled"] } },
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

# FIR copy and status

## When to use

- "FIR ki copy download karni hai"
- "Check my FIR status in Rajasthan"
- "thane me FIR darj hui thi, uska number se status batao"

## What you need

The police station, district, FIR number and year, or the complainant's name. Ask for what is missing.

## Steps

1. Open the FIR search on https://police.rajasthan.gov.in in the OpenClaw browser.
2. Enter district, police station, FIR number and year, as the form asks; read the result: FIR date, sections, status.
3. To download the copy, use the download option on the result page and send the file to the user. If no download is offered, say so and link the official page.
4. If the FIR is not found, check the number and year with the user. A recent FIR may not be uploaded yet; say to ask the police station.
5. Never advise on the merits of the case; for legal advice point to a lawyer or the free legal aid skill `in-legal-aid-nalsa`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep names of victims or accused, addresses or FIR text after answering. Never store full Aadhaar numbers.

## Reply

Answer in the user's language.
First line: FIR number, station, date and status. Then sections and the next action.

## Sources

https://police.rajasthan.gov.in
