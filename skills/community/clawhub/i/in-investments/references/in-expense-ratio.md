---
name: in-expense-ratio
description: Compare the expense ratios of mutual funds and work out how much cost cuts your returns over the years (TER, expense ratio, index fund, direct plan).
homepage: https://www.amfiindia.com/investor/navs
metadata:
  {
    "openclaw": {
      "emoji": "📉",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "investors"
      ],
      "evidence": "https://www.amfiindia.com/investor/navs",
      "checked": "2026-12-19"
    }
  }
---

# Compare fund costs

## When to use

- "kaunsa index fund sasta hai"
- "Ye do funds ka expense ratio compare karo"
- "Which Nifty 50 index fund has the lowest cost?"

## What you need

The names of the funds to compare, whether Direct or Regular plan, the amount invested, and the number of years.

## Steps

1. Ask for the fund names and plan type. Compare the same plan type for each.
2. Open each fund house's own page for the scheme and read the total expense ratio (TER). Fund houses publish this on their sites. A past AMFI TER page link returned 404, so do not use it.
3. Use the NAV and fund list at https://www.amfiindia.com/investor/navs to confirm the exact scheme and plan names.
4. List fund, plan, TER and the date of the figure. If a figure is not on an official page, say it was not found.
5. Compute the cost drag: for growth rate r and TER t, value after n years is amount times (1 + r - t) to the power n. Show the gap between the funds and label it an estimate.
6. Do not rank funds as best. Explain that cost is one of several factors. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Show a short table of fund and TER, then the cost gap over the years, then a note that it is an estimate.

## Sources

https://www.amfiindia.com/investor/navs
