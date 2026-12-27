---
name: in-sebi-scores
description: Draft an investor complaint to the broker and exchange, then file it on SEBI SCORES (SCORES, broker complaint, demat, shares transfer).
homepage: https://scores.sebi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📈", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["investors", "salaried"],
        "evidence": "https://www.sebi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Investor complaint on SEBI SCORES

## When to use

- "Broker ne shares transfer nahi kiye"
- "Demat me galat charge laga"
- "How do I complain to SEBI about my broker?"

## What you need

The broker or company name, the issue, dates, amounts, client ID (last four digits shown back), and whether the user already complained to the broker or exchange.

## Steps

1. Check the order: complain to the broker or company first, then the exchange, then SEBI SCORES. If the user has not done the first, help draft it.
2. Draft the complaint: the entity, the issue, dates, amounts, what was asked of the broker and its reply, and the relief wanted.
3. Open https://scores.sebi.gov.in/ in the OpenClaw browser and ask the user to sign in or register. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
4. Fill the SCORES form with the approved text, choose the entity, attach files the user sends, and submit after approval.
5. Read out the complaint number and tell the user to track it on the same site.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://scores.sebi.gov.in/
https://www.sebi.gov.in/
