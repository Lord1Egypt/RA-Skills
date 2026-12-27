---
name: in-nre-fd-rate-compare
description: Compare NRE, NRO and FCNR(B) fixed deposit rates across major Indian banks for a tenor (NRE FD rate, FCNR, best NRI FD rate)
homepage: https://sbi.co.in
metadata:
  {
    "openclaw": { "emoji": "📊" },
    "india":
      {
        "area": "nri",
        "access": "document",
        "languages": ["en", "hi", "ml", "gu", "pa"],
        "users": ["nris"],
        "evidence": "https://www.business-standard.com/economy/news/nri-deposit-inflows-dip-to-8-3-billion-in-april-october-shows-rbi-data-125122201089_1.html",
        "checked": "2026-12-19",
      },
  }
---

# NRE/FCNR FD rate comparison

## When to use

- "Best NRE FD rate right now?"
- "Sabse zyada NRE FD rate kaun sa bank de raha hai?"
- "Compare FCNR and NRE FD for 2 years"

## What you need

Deposit type (NRE, NRO, FCNR(B)), tenor, amount and currency. If the user sends a bank rate screenshot or PDF, read that.

## Steps

1. Ask the deposit type, tenor and currency. There is no central rate API.
2. Fetch each bank's public NRI deposit rate page with web_fetch, starting with https://sbi.co.in. Use HDFC and ICICI bank pages only from links the user gives or the bank's own site you reach from the bank homepage.
3. Read the rate for the tenor, and the date shown on the page. If a page has no date, say so.
4. Show a short table: bank, tenor, rate, date of the page, source link. Say that rates change often and the bank's branch or app quote is final.
5. If a page cannot be read (script-only page, captcha, outage), say which bank and ask the user to send a screenshot.
6. Do not recommend a bank. Mention that tax and repatriation differ between NRE, NRO and FCNR(B), and offer `in-nre-vs-nro-explainer`.

## Privacy

Do not keep account or customer ID numbers from screenshots.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://sbi.co.in
https://www.business-standard.com/economy/news/nri-deposit-inflows-dip-to-8-3-billion-in-april-october-shows-rbi-data-125122201089_1.html
