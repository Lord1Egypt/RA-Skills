---
name: in-mf-capital-gains
description: Compute short and long-term capital gains on mutual fund redemptions from a CAMS or KFintech statement (MF tax, STCG, LTCG, capital gain statement).
homepage: https://incometax.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📊" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["investors", "salaried"],
        "evidence": "https://www.incometax.gov.in/iec/foportal/",
        "checked": "2026-12-19",
      },
  }
---

# Capital gains from mutual funds

## When to use

- "is saal ka MF tax kitna banta hai"
- "Calculate my mutual fund capital gains from this statement"
- "Fund bechne par kitna gain hua?"

## What you need

The capital gains statement for the financial year as a PDF or Excel, from CAMS or KFintech.
Ask for the financial year and whether the user redeemed from more than one fund house.

## Steps

1. Read the statement and list each redemption: fund, scheme type (equity or debt), purchase date, sale date, units, purchase cost and sale value.
2. Class each as short-term or long-term by the holding period and the scheme type in the statement. Use the statement's own gain columns where it gives them.
3. Add up the gains and losses by group and show the totals. Losses can be set off as the tax rules allow; read the current rules on https://incometax.gov.in/ and do not state rates, limits or exemptions from memory.
4. If the statement shows units bought before a cut-off date with a grandfathered value, use the statement's cost; do not recompute it.
5. Say that the figure is an estimate to explain the statement, not tax advice, and that the user should confirm with a chartered accountant or the income tax portal.
6. Offer to arrange the numbers for ITR with the `in-itr-schedule-cg` skill.

## Privacy

Do not store PAN, folio numbers or email from the statement. Show folios only as the last four digits.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: total short-term and long-term gain or loss for the year. Then a table by fund and the next action.

## Sources

https://incometax.gov.in/
