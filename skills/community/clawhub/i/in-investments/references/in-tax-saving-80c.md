---
name: in-tax-saving-80c
description: Compare Section 80C options (ELSS, PPF, NPS, FD) by lock-in and old versus new tax regime for a salaried person (80C, tax saving, ELSS, PPF)
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.incometax.gov.in/iec/foportal/",
        "checked": "2026-12-19",
      },
  }
---

# 80C tax-saving picker

## When to use

- "80C me kya karun"
- "ELSS ya PPF, kaun sa better hai meri salary par?"
- "Is 80C useful in the new tax regime?"
- The user sends a payslip or Form 16 and asks what to invest in before March.

## What you need

Ask for: yearly salary, which regime they use or plan to use (old or new), what they have already put under 80C (EPF, life insurance, tuition fees, home loan principal), and how long they can lock the money.
If a payslip or Form 16 is sent, read EPF and gross salary from it.

## Steps

1. This skill uses no external API; work from the user's numbers and the rules on https://www.incometax.gov.in/iec/foportal/.
2. Open the income tax portal page with `web_fetch` to confirm the current 80C limit and which regime allows the deduction.
   If the page is down or changed, say you could not confirm and ask the user to check it.
3. Say plainly that the new regime generally does not allow 80C, so the choice of regime comes first.
   Offer to compare tax in both regimes only if the user gives full income and deduction numbers; label the result an estimate.
4. List the options with lock-in and risk, each in one line: ELSS (market risk, short lock-in), PPF (government scheme, long lock-in), NPS (retirement-linked, locked until later), tax-saving FD (fixed return, fixed lock-in).
   Confirm each lock-in period on the official page of that scheme before stating a number.
5. Match to the user: how much 80C room is left, their time horizon, their risk comfort.
6. Do not name one product as the best.
   Give the trade-offs and suggest a chartered accountant or SEBI-registered adviser for the final choice.

## Privacy

Do not keep salary figures, PAN or investment account numbers in memory or files.
Show only the last four digits of any account back.

## Reply

Reply in the user's language, short.
First line: how much 80C room is left, or whether 80C matters in their regime.
Then a short option list with lock-in, and the next action before 31 March.
Say this is general information, not tax advice.

## Sources

https://www.incometax.gov.in/iec/foportal/
