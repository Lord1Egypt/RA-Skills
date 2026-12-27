---
name: in-fisher-fishing-warning
description: Read Kerala sea and high wave warnings for fishers from KSDMA and INCOIS before going to sea (kadal, fisherman warning)
homepage: https://incois.gov.in
metadata:
  {
    "openclaw": {"emoji": "🎣"},
    "india":
      {
        "area": "state-kerala",
        "access": "document",
        "languages": ["ml", "en"],
        "users": ["fishers"],
        "evidence": "https://sdma.kerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Fisherman weather and sea warnings

## When to use

- "Kadalil pokaan pattumo"
- "INCOIS alert"
- "ഇന്ന് കടലിൽ പോകാമോ?"

## What you need

The district or coast and the day, or the warning text or image the user received.

## Steps

1. If the user sent a warning message or image, read it: area, type of alert, validity period.
2. Otherwise open https://sdma.kerala.gov.in with web_fetch and find the latest daily warnings, including the fisherman warning. Read the entry for the user's coast and the date.
3. For ocean state and wave alerts also read https://incois.gov.in. No API is available, so read the public pages only.
4. Report the alert exactly as written: type, area, time window. Do not turn it into a 'safe' verdict.
5. If any warning for the user's coast is in force, say plainly not to go, and to follow local fisheries and disaster authority instructions.
6. If pages are down or old, say so, give the links and tell the user to ask the harbour or local authority.

## Privacy

Do not keep personal details from the user's documents beyond this task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the warning for the coast and date, or 'no warning found, check the official page'. Then the time window and the source.

## Sources

https://sdma.kerala.gov.in
https://incois.gov.in
