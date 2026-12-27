---
name: in-ipo-calendar
description: List open and upcoming IPOs with price band, lot size and subscription status from NSE (IPO calendar, upcoming IPO, price band, GMP, koi IPO khula).
homepage: https://www.nseindia.com/market-data/all-upcoming-issues-ipo
metadata:
  {
    "openclaw": { "emoji": "🗓️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students"],
        "evidence": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
        "checked": "2026-12-19",
      },
  }
---

# Upcoming IPOs and GMP

## When to use

- "koi IPO khula hai?"
- "Which IPOs are open this week?"
- "Upcoming IPO ki list aur price band batao"

## What you need

Nothing required. Ask whether the user wants open issues, upcoming ones or one named IPO.

## Steps

1. Open https://www.nseindia.com/market-data/all-upcoming-issues-ipo in the OpenClaw browser. The page is public and needs no login. There is no documented open API.
2. Read the table: company, issue open and close dates, price band, lot size and the issue type. If a subscription column or link is present, read it.
3. If the page does not load, shows a block, or the table is empty, say so and give the link. Do not quote numbers from memory.
4. GMP (grey market premium) is not an official figure and is not on the NSE page. If the user asks for it, say that it is unofficial and unreliable, and do not quote one.
5. Mention that BSE also lists issues; the user can check the offer document for any IPO before applying.
6. If the user wants to apply, point to the `in-ipo-apply-upi` skill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing personal is needed; do not keep any details.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: number of IPOs open now. Then one line per IPO with dates, price band and lot size, then the next action.

## Sources

https://www.nseindia.com/market-data/all-upcoming-issues-ipo
