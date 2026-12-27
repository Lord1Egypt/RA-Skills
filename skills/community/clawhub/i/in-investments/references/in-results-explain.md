---
name: in-results-explain
description: Summarise a listed company's quarterly results filing in simple words from the BSE announcements page (quarterly results, revenue, profit, BSE, filing).
homepage: https://www.bseindia.com/corporates/ann.html
metadata:
  {
    "openclaw": { "emoji": "📰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["investors"],
        "evidence": "https://www.bseindia.com/",
        "checked": "2026-12-19",
      },
  }
---

# Explain quarterly results

## When to use

- "is company ka result achha tha?"
- "Explain Infosys quarterly results in simple words"
- "Is quarter me profit badha ya ghata?"

## What you need

The company name or BSE scrip code, and which quarter. If the user sends the results PDF, use that.

## Steps

1. Open https://www.bseindia.com/corporates/ann.html in the OpenClaw browser, search the company, and choose the results announcement for the quarter.
2. Open the filing and read revenue, operating profit, net profit, and the same quarter last year and the previous quarter.
3. Explain each change in plain words, with the figures from the filing and its date. Use the management's notes only as written.
4. Say what the filing does not show. Do not predict the share price and do not tell the user to buy or sell.
5. If the page is down, the search fails, or there is a captcha, ask the user to send the PDF or open the page themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing personal is kept.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: profit and revenue up or down against last year, with the figures. Then two or three plain points.

## Sources

https://www.bseindia.com/corporates/ann.html
https://www.bseindia.com/
