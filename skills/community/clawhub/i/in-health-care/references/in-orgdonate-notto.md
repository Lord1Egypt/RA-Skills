---
name: in-orgdonate-notto
description: Guide an organ donation pledge on the NOTTO portal after the user chooses to proceed and enters the details themselves (NOTTO, organ donor, pledge).
homepage: https://notto.mohfw.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🫀", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://notto.mohfw.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Organ donation pledge

## When to use

- "organ donate karna hai"
- "How do I pledge my organs?"
- "Organ donation ka pledge kaise karte hain"

## What you need

The user's decision to pledge. A pledge is personal, so confirm the user wants to proceed. Their own name, date of birth, address and contact details, which the user enters.

## Steps

1. Ask whether the user is sure and whether they have told their family. Say that family consent matters at the time of donation, as the portal explains.
2. Open https://notto.mohfw.gov.in/ in the OpenClaw browser and find the donor pledge or registration page.
3. Read the page's instructions to the user in plain words: what organs or tissues can be pledged and what the form asks.
4. Let the user enter their personal details. Read the form back before moving on. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
5. Stop before submitting and follow the Approval section.
6. After submission, tell the user to save the pledge certificate or number the page gives, and to share it with family.
7. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say whether the pledge went through and where the certificate is saved, then suggest telling family.

## Sources

https://notto.mohfw.gov.in/
