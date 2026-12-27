---
name: in-trading-pnl
description: Read a broker P&L Excel or PDF and show the real net profit after brokerage, taxes and charges (trading profit, F&O, intraday, P&L statement)
homepage: https://www.sebi.gov.in/reports-and-statistics/research/sep-2024/study-analysis-of-profit-and-loss-of-individual-traders-dealing-in-equity-f-o-segment_86906.html
metadata:
  {
    "openclaw": { "emoji": "📊" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["traders"],
        "evidence": "https://www.sebi.gov.in/reports-and-statistics/research/sep-2024/study-analysis-of-profit-and-loss-of-individual-traders-dealing-in-equity-f-o-segment_86906.html",
        "checked": "2026-12-19",
      },
  }
---

# Understand my trading P&L

## When to use

- "Mera trading profit kitna hai"
- "Broker P&L me profit dikh raha hai, charges ke baad kitna bacha?"
- "Read this P&L report and tell me my real net."
- The user sends a P&L Excel or PDF from their broker.

## What you need

The broker's P&L statement as Excel, CSV or PDF, for one financial year or a stated period.
If the charges are in a separate sheet or the contract notes, ask for those too.

## Steps

1. Read the file.
   Split the rows by segment: equity delivery, intraday, futures, options.
2. Pull out for each segment: gross realised profit or loss, and the charges the statement lists (brokerage, STT, exchange charges, GST, SEBI fee, stamp duty, DP charges).
3. Compute net = gross realised result minus all listed charges.
   If the statement shows no charges, say the net is not final and ask for the charges report or contract notes.
4. Show a small table: segment, gross, charges, net.
   Also show total charges as a share of gross profit.
5. Say that unrealised (open) positions are not in a realised P&L and that tax treatment differs by segment.
   Do not compute tax; explain that the broker's tax P&L and a chartered accountant are the right place.
6. If asked whether this is typical, note that SEBI's study on individual F&O traders is at the linked page, which may have moved; tell the user to check it and not to rely on a number from memory.
7. If the file is unreadable or the columns are unclear, say which part and ask for a clearer export.

## Privacy

Do not keep client IDs, PAN, demat or bank numbers, or trade-by-trade rows in memory or files.
Show only the last four digits of any ID back.

## Reply

Reply in the user's language, short.
First line: net result after charges for the period, with a plain word for profit or loss.
Then the segment table and the biggest charge.
Say this is a reading of the statement, not advice.

## Sources

https://www.sebi.gov.in/reports-and-statistics/research/sep-2024/study-analysis-of-profit-and-loss-of-individual-traders-dealing-in-equity-f-o-segment_86906.html
