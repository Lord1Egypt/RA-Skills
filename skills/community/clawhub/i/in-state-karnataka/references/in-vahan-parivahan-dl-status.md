---
name: in-vahan-parivahan-dl-status
description: Check driving licence or learner licence application status with the Karnataka Transport Department (DL status, Sarathi, learner licence).
homepage: https://parivahan.gov.in/parivahan/
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["drivers", "students"],
        "evidence": "https://transport.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Driving licence status

## When to use

- "DL status Karnataka"
- "learning licence test slot"
- "Mera driving licence application ka status batao Karnataka"

## What you need

The application number and date of birth. For a learner test slot, ask for the application number.

## Steps

1. Open https://parivahan.gov.in/parivahan/ in the OpenClaw browser, go to the Sarathi driving licence services and choose Karnataka as the state. There is no open API.
2. Choose the application status option, enter the application number and date of birth. Ask the user to type the captcha or send it in chat for this one use.
3. Read the status and, for a learner licence, the test date or slot if shown. Explain what the stage means and the next step.
4. For state transport department news or forms, see https://transport.karnataka.gov.in.
5. If the portal is down or has changed, say so and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://parivahan.gov.in/parivahan/
https://transport.karnataka.gov.in
