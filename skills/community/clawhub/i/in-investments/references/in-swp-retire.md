---
name: in-swp-retire
description: Simulate how long a systematic withdrawal plan (SWP) lasts for retirement income from your corpus, return and monthly need (SWP, retirement, monthly income)
homepage: https://www.pfrda.org.in/
metadata:
  {
    "openclaw": { "emoji": "🏖️" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "pre-retirees"],
        "evidence": "https://www.pfrda.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# SWP and retirement income

## When to use

- "Retirement par monthly kaise nikalun"
- "Mere 50 lakh se kitne saal tak 30,000 mahina nikal sakta hoon?"
- "Will my corpus last if I withdraw 4 percent a year?"
- The user sends a fund statement and asks how much to withdraw.

## What you need

Ask for: current corpus, monthly withdrawal wanted, expected yearly return, expected yearly inflation, and years the money must last.
If the user does not know the return, offer three cases (for example low, middle, high) and say they are assumptions, not promises.
If a statement is sent, read the current value from it.

## Steps

1. This skill uses no external API; compute from the numbers the user gives.
2. Month by month: balance = balance x (1 + monthly return) - withdrawal.
   Raise the withdrawal each year by the inflation rate if the user wants it to keep its buying power.
3. Report the month the balance reaches zero, or the balance after the target years.
4. Run the three return cases and show them in a small table: years the money lasts, and balance at the end.
5. Show the starting withdrawal rate (yearly withdrawal divided by corpus) and say that a high rate makes running out earlier more likely.
6. Say what is not counted: tax on gains, exit load, fund charges and market falls early in retirement.
7. For pension products, point to https://www.pfrda.org.in/ and suggest a SEBI-registered adviser for decisions.

## Privacy

Do not keep the corpus, folio numbers or PAN in memory or files.
Show only the last four digits of any folio or account back.

## Reply

Reply in the user's language, short.
First line: how long the money lasts in the middle case.
Then the three-case table and one line on the biggest risk.
Say these are estimates from the user's assumptions, not advice.

## Sources

https://www.pfrda.org.in/
