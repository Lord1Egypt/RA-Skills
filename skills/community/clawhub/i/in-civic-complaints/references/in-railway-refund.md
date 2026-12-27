---
name: in-railway-refund
description: File a TDR and track the refund for a failed, cancelled or missed IRCTC ticket (TDR, IRCTC refund, ticket cancel, waitlist).
homepage: https://www.irctc.co.in/
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["travellers"],
        "evidence": "https://www.irctc.co.in/",
        "checked": "2026-12-19",
      },
  }
---

# IRCTC ticket refund (TDR)

## When to use

- "Ticket cancel par refund nahi aaya"
- "TDR file karo"
- "IRCTC deducted money but no ticket"

## What you need

PNR number, journey date, and the reason: train cancelled, missed, partly travelled, or payment failure. Ask which one applies.

## Steps

1. Open https://www.irctc.co.in/ in the OpenClaw browser and ask the user to sign in. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
2. Open the user's booked ticket history, find the ticket by PNR, and check the status and any refund already shown.
3. Find the TDR or refund filing option for that ticket. Read the reason options and the time limit shown on the page, and tell the user. Do not state a deadline from memory.
4. Select the reason the user confirmed, fill any text field with a short factual note, and show everything before filing.
5. After filing, read out the TDR reference and tell the user to check the refund on the same site, and in their bank statement.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://www.irctc.co.in/
