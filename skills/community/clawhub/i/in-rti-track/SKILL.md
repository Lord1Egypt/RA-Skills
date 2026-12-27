---
name: in-rti-track
description: Track an RTI by registration number, watch the 30-day reply deadline and say when to file a first appeal (RTI status, RTI 30 din).
homepage: https://rtionline.gov.in/request/status.php
metadata:
  {
    "openclaw": { "emoji": "⏱️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "students"],
        "evidence": "https://theprint.in/india/rejection-rate-of-rti-applications-came-down-to-3-26-per-cent-in-2024-25-centre-in-rajya-sabha/2886538",
        "checked": "2026-12-19",
      },
  }
---

# Track RTI status and deadline

## When to use

- "RTI ka 30 din ho gaya, ab kya"
- "Status of RTI-2026-xxxx"
- "Has my RTI been replied to?"

## What you need

The RTI registration number, the email or mobile used, and the filing date. Ask for any missing item.

## Steps

1. Open https://rtionline.gov.in/request/status.php in the OpenClaw browser.
2. Enter the registration number and the email the user gave, then ask the user to type the captcha. An OTP goes to the user's email or mobile; ask them to enter it. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
3. Read the status, the date of the last action and any reply text.
4. Count 30 days from the filing date. If no reply came by then, tell the user they can file a first appeal and offer the `in-rti-first-appeal` skill.
5. If a reply is attached, offer the `in-rti-reply-explain` skill. Offer to set a reminder; create it only after the user says yes.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://rtionline.gov.in/request/status.php
