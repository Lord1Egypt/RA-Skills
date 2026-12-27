---
name: in-lumpsum-vs-sip
description: Compare a lumpsum investment with SIP over a fund's past NAV history, for illustration only (lumpsum vs SIP, ek saath ya SIP, mutual fund returns).
homepage: https://api.mfapi.in/
metadata:
  {
    "openclaw": { "emoji": "⚖️" },
    "india":
      {
        "area": "investments",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.5paisa.com/blog/sip-contributions-reach-record-rs32490-crore-in-september-2026",
        "checked": "2026-12-19",
      },
  }
---

# Lumpsum vs SIP

## When to use

- "ek saath lagau ya SIP?"
- "Compare lumpsum vs SIP for Parag Parikh Flexi Cap over 5 years"
- "Bonus mila hai, 5 lakh ek saath daalun ya SIP karun?"

## What you need

The fund name, the amount, the period in years, and the SIP frequency (monthly by default).
If the fund name is unclear, ask for the plan and the option (direct or regular, growth).

## Steps

1. Find the scheme code by fetching https://api.mfapi.in/mf/search?q=<fund name> with web_fetch. URL-encode the name; do not build a shell command from it.
2. Fetch the history from https://api.mfapi.in/mf/<schemeCode>. This is an unofficial community API; say so, and cross-check the latest NAV with the AMFI file if in doubt.
3. Lumpsum: units = amount / NAV at the start date; value now = units x latest NAV.
4. SIP: split the same amount into equal monthly instalments over the same period, using the NAV on or after each instalment date; sum the units and multiply by the latest NAV. Compare the final values and the annualised returns (XIRR) for each.
5. Run at least two different start dates, because the result depends heavily on the market on the start date. Say that this is past data and does not predict anything.
6. If the API is down or the fund has less history than asked, say so and use the available period.

## Privacy

Nothing personal is needed. Do not keep the amounts.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: which option had the higher value in the test and by how much. Then the table of both options for each start date and a one-line caution that it is illustrative.

## Sources

https://api.mfapi.in/
https://www.5paisa.com/blog/sip-contributions-reach-record-rs32490-crore-in-september-2026
