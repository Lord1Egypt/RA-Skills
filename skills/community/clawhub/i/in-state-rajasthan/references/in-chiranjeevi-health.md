---
name: in-chiranjeevi-health
description: Explain Rajasthan Chiranjeevi and MAA health scheme eligibility, empanelled hospitals and cashless claim steps (Chiranjeevi yojana, MAA card).
homepage: https://health.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://health.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Chiranjeevi and MAA health scheme

## When to use

- "Chiranjeevi me ilaj kaha hoga"
- "Chiranjeevi me ilaj kahan hoga?"
- "Is my family eligible for MAA health cover?"

## What you need

The family details the scheme asks for, the district and the illness or procedure if known. Ask for what is missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://health.rajasthan.gov.in and find the scheme page and its empanelled hospital list. The list is public.
2. Read the eligibility and the cashless process as the page states them and match the user's family to them.
3. If the user wants a hospital, search the list by district and name, and read the hospital's listed specialities.
4. Explain the usual claim path only as written on the page, for example registration at the hospital desk. If the page does not say, tell the user to ask the hospital's scheme desk.
5. If the page is down or the list is missing, give the link and say to check it; for an emergency, tell the user to go to the nearest hospital first.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store health details or card numbers; show only last four digits. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://health.rajasthan.gov.in
