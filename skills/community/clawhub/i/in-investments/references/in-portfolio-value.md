---
name: in-portfolio-value
description: Value mutual fund holdings today from a CAS or a units list using the latest AMFI NAVs (portfolio value, NAV, units, CAS, current value).
homepage: https://portal.amfiindia.com/spages/NAVAll.txt
metadata:
  {
    "openclaw": { "emoji": "📊" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["investors", "salaried"],
        "evidence": "https://www.5paisa.com/blog/sip-contributions-reach-record-rs32490-crore-in-september-2026",
        "checked": "2026-12-19",
      },
  }
---

# My portfolio value today

## When to use

- "aaj mera portfolio kitna hai"
- "What is my mutual fund portfolio worth today?"
- "Mere funds ka current value batao"

## What you need

A CAS PDF, or a list of scheme names with units held. For invested amounts, the purchase cost or the CAS transaction list.

## Steps

1. Read the units per scheme from the CAS or the list.
2. Fetch https://portal.amfiindia.com/spages/NAVAll.txt with web_fetch. Each line has scheme code, ISIN, scheme name, NAV and date, separated by semicolons.
3. Match each scheme by ISIN or exact name and plan (direct or regular, growth or IDCW). If two lines match, ask the user instead of choosing.
4. Value = units times NAV. Show per scheme and total, and the NAV date. If the CAS gives invested cost, show gain and gain percent as simple arithmetic.
5. If the file does not open or is stale, say so and ask the user to check the NAV on the AMC or AMFI site; do not use remembered NAVs.

## Privacy

Do not keep folio numbers or holdings after the answer.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: the key number or answer. Then the assumptions used, then the next action.

## Sources

https://portal.amfiindia.com/spages/NAVAll.txt
