---
name: in-explain-cas
description: Read a CAMS or KFintech CAS PDF and explain your mutual fund holdings, gain or loss and XIRR in plain words (CAS, consolidated account statement, XIRR).
homepage: https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement
metadata:
  {
    "openclaw": {
      "emoji": "📄"
    },
    "india": {
      "area": "investments",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "first-time investors",
        "salaried"
      ],
      "evidence": "https://www.5paisa.com/blog/sip-contributions-reach-record-rs32490-crore-in-september-2026",
      "checked": "2026-12-19"
    }
  }
---

# Explain my mutual fund statement

## When to use

- "ye CAS PDF samjhao, kitna profit hua?"
- "Explain my mutual fund statement"
- "Mere mutual fund ka XIRR kitna hai?"

## What you need

The CAS PDF. The password is PAN plus date of birth; ask the user to open it or give the password for this one use.
If the user has none, they can request one from CAMS or KFintech.

## Steps

1. Ask for the CAS PDF and read it on the device; do not upload it elsewhere.
2. List each folio: AMC, scheme, plan (Regular or Direct), units, NAV date, current value and invested cost.
3. Compute gain or loss per scheme and in total: value minus cost. Quote the XIRR if the statement prints it; otherwise compute it from the dated transactions and label it an estimate.
4. Explain each term used in one plain sentence: units, NAV, folio, SIP, redemption.
5. Flag Regular plans (see `in-direct-vs-regular`) and ELSS schemes (see `in-elss-lockin`) for follow-up.
6. To request a statement, point to the CAMS or KFintech pages in Sources.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.
Do not keep the PDF password or full folio numbers.

## Reply

Answer in the user's language, short, with the key fact first.
Total value, total gain or loss and XIRR first, then a short list of schemes, then one next action.

## Sources

https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement
https://mfs.kfintech.com/investor/General/ConsolidatedAccountStatement
