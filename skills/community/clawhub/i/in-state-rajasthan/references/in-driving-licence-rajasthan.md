---
name: in-driving-licence-rajasthan
description: Guide a learner licence or driving licence application, slot and status for Rajasthan RTOs on Sarathi (learner licence kaise banega, DL, RTO).
homepage: https://sarathi.parivahan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "youth"],
        "evidence": "https://transport.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan learner and driving licence

## When to use

- "learner licence kaise banega"
- "What is the status of my driving licence application?"

## What you need

The user's application number, date of birth and the licence type. Ask for what is missing.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://sarathi.parivahan.gov.in, choose Rajasthan as the state, and find the service the user needs. The state transport page is https://transport.rajasthan.gov.in.
2. Read the service page for the document list, fee, test or slot rules; quote only what the page shows.
3. For a new application, go through the form fields as a guide, fill from what the user gives, and stop before submit, fee payment or slot booking.
4. For status, enter the application number and date of birth and read the stage.
5. Ask the user to type any OTP or captcha. If the site is down or changed, give the links and ask the user to try later or visit the RTO.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of Aadhaar and application numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://sarathi.parivahan.gov.in
https://transport.rajasthan.gov.in
