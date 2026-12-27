---
name: in-bijli-complaint
description: Register a no-power or meter and billing complaint with the Rajasthan discom and escalate it (bijli complaint, light nahi aa rahi).
homepage: https://jvvnl.org
metadata:
  {
    "openclaw": { "emoji": "💡", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "households"],
        "evidence": "https://energy.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan bijli complaint

## When to use

- "light nahi aa rahi"
- "Light nahi aa rahi, complaint kaise karu?"
- "My meter reading looks wrong, how do I complain?"

## What you need

The K number or consumer number, the address, the discom (JVVNL, AVVNL or JdVVNL) and the problem. If unsure of the discom, ask the district or check the bill.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Identify the discom from the bill or district. The Jaipur discom site is https://jvvnl.org; the department page is https://energy.rajasthan.gov.in.
2. Open the discom site in the browser and find the complaint or consumer service option. Read the helpline or complaint page it shows; do not quote any number from memory.
3. Fill the complaint form from what the user gives: K number, address, type of fault, and a short description. Stop before submit and show it.
4. After the user says yes, submit and note the complaint number the page gives.
5. If the fault is not fixed, tell the user to quote the complaint number and use the escalation or grievance link shown on the same site.
6. If the site is down or has changed, give the portal links and ask the user to try again later or visit the local discom office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of the K number back. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://energy.rajasthan.gov.in
https://jvvnl.org
