---
name: in-nav-check
description: Give today's NAV and recent returns for a named mutual fund from AMFI data (NAV, mutual fund NAV, SBI Bluechip NAV, AMFI).
homepage: https://api.mfapi.in/
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "investments",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["investors"],
        "evidence": "https://portal.amfiindia.com/spages/NAVAll.txt",
        "checked": "2026-12-19",
      },
  }
---

# Check fund NAV

## When to use

- "SBI bluechip ka NAV kya hai"
- "NAV of Parag Parikh Flexi Cap"
- "Aaj ka NAV kitna hai aur 1 saal me kitna badha?"

## What you need

The fund name, plan (direct or regular) and option (growth or IDCW).
If the name matches several schemes, ask which one.

## Steps

1. Fetch https://portal.amfiindia.com/spages/NAVAll.txt with web_fetch. It is a daily semicolon-separated file; the columns are scheme code, ISIN, scheme name, NAV and date. www.amfiindia.com redirects to this portal.
2. Find the lines whose scheme name matches the fund, plan and option. If several match, list them and ask. Report the NAV and its date.
3. For returns, fetch https://api.mfapi.in/mf/<schemeCode> with the scheme code from the file. This is an unofficial community API; say so. Compare the latest NAV with the NAV about 1, 3 and 5 years back and show the percentage change; annualise for periods over a year.
4. NAV is published after market hours and may be a day old; say the date shown.
5. If the file is down or the fund is not found, say so and give the link. Do not quote a NAV from memory.

## Privacy

Nothing personal is needed. Do not keep any details.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the scheme name, NAV and date. Then returns for 1, 3 and 5 years if available, then a note that past returns do not predict the future.

## Sources

https://portal.amfiindia.com/spages/NAVAll.txt
https://api.mfapi.in/
