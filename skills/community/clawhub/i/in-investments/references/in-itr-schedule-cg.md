---
name: in-itr-schedule-cg
description: Turn a broker or mutual fund P&L into ITR Schedule CG capital gains entries (capital gains, STCG, LTCG, AIS, ITR shares profit).
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🧮" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "traders"],
        "evidence": "https://www.incometax.gov.in/iec/foportal/",
        "checked": "2026-12-19",
      },
  }
---

# Fill ITR capital gains schedule

## When to use

- "ITR me shares ka profit kaise bharun"
- "Fill Schedule CG from my Zerodha tax P&L"
- "Mutual fund aur shares ke capital gains ITR me kaise dikhaun?"

## What you need

The broker or MF tax P&L file (PDF or Excel), and the user's AIS if available, downloaded from https://www.incometax.gov.in/ .
Ask for the financial year and whether the user holds shares, mutual funds or both.

## Steps

1. Read the P&L and split rows into short-term and long-term, by the holding period shown, and by asset type: listed shares, equity mutual funds, other funds.
2. Add up for each group: sale value, purchase cost, and gain or loss. Show the rows that go to each section of Schedule CG as the ITR form lists them. Read the form's section names from the form the user is using; do not rely on memory.
3. Compare the totals with the capital gains in the AIS. If they differ, list the differences, such as missing trades or a different cost basis, and ask the user to check.
4. Do not state tax rates, exemption limits or due dates from memory; point to the income tax portal and say to check the current rules there or with a chartered accountant.
5. Give the user a clean table to copy into the portal. The skill does not file the return.

## Privacy

Do not store PAN, broker client IDs or bank details from the files. Keep totals only during the chat.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: net short-term and long-term gain or loss, as computed. Then the table by section, the mismatches with AIS, and the next action.

## Sources

https://www.incometax.gov.in/iec/foportal/
