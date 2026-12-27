---
name: in-mnp-fraud-check
description: Check a fake 'SIM upgrade 4G/5G' call that asks for an OTP or a digit press, and know what to do (SIM upgrade scam, OTP fraud, vishing)
homepage: https://www.sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🚨" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "everyone"],
        "evidence": "https://www.angelone.in/news/economy/chakshu-under-sanchar-saathi-reports-fraud-39-43-lakh-mobiles-disconnected-over-1-000-crore-loss-prevented",
        "checked": "2026-12-19",
      },
  }
---

# Fake 'SIM upgrade 4G/5G' scam check

## When to use

- "SIM upgrade ke liye OTP bola"
- The user sends a document, SMS or screenshot about this.

## What you need

What the caller said, the caller's number if visible, and whether the user shared any OTP or pressed any digit.
A screenshot of the call log or SMS if available.

## Steps

1. Ask exactly what the caller asked: an OTP, a digit to press, a link, or an app to install.
2. Tell the user plainly: a real operator does not need an OTP or a key press over a phone call to upgrade a SIM to 4G or 5G. Upgrades are not done this way; ask the user to verify only through the operator's official app, website or store.
3. If the user already shared an OTP or pressed a digit, tell them to call their operator's official helpline at once from the operator's own site, check whether the SIM has stopped working, and call 1930 if money has been lost.
4. If no money was lost, offer to prepare a Chakshu report with the `in-report-spam-chakshu` skill.
5. Do not call back the number or open links the caller sent.
6. For DoT advisories, link https://dot.gov.in and https://www.sancharsaathi.gov.in/ and say to check them for current alerts.

## Privacy

Do not keep the caller's number or the user's OTPs after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.sancharsaathi.gov.in/
https://dot.gov.in
