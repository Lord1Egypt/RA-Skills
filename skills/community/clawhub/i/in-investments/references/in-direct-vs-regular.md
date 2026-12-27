---
name: in-direct-vs-regular
description: Find out whether your mutual funds are Regular or Direct plans from a CAS and estimate the commission cost over years (regular plan, direct plan, commission).
homepage: https://www.amfiindia.com/investor/navs
metadata:
  {
    "openclaw": {
      "emoji": "🧮"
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
        "rural investors",
        "salaried"
      ],
      "evidence": "https://www.sebi.gov.in/investor.html",
      "checked": "2026-12-19"
    }
  }
---

# Am I in a regular plan

## When to use

- "mera agent commission le raha hai kya"
- "Mera fund regular plan me hai ya direct?"
- "Am I paying commission on my mutual funds?"

## What you need

A CAS from CAMS or KFintech, or any statement showing the scheme names.
The user's assumed growth rate and years if they want a cost estimate.

## Steps

1. Read the CAS and list each scheme with the plan type shown in the name: Regular or Direct.
2. For Regular schemes, say that part of the cost goes to the distributor as commission. The AMFI NAV file lists the Regular and Direct plan of the same fund; read it at https://www.amfiindia.com/investor/navs if the user wants to compare.
3. To estimate the cost, ask for or note the difference in expense ratio from the scheme's factsheet. Do not guess it.
4. Compute: value after n years at growth r for the Direct plan, and at r minus the difference for the Regular plan. Show the gap and label it an estimate.
5. Do not tell the user to switch. Explain that switching can have exit load and tax, and send them to the `in-exit-load-check` skill and a SEBI-registered adviser.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Say how many schemes are Regular and how many Direct, then the estimated cost gap, then the next step.

## Sources

https://www.sebi.gov.in/investor.html
https://www.amfiindia.com/investor/navs
