---
name: in-mobile-theft-police
description: Draft a lost or stolen phone police complaint and prepare for the CEIR block (FIR, e-FIR, CEIR, IMEI, mobile chori)
homepage: https://www.sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🚔" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Draft FIR for lost phone

## When to use

- "FIR kaise likhein"
- The user sends a document, SMS or screenshot about this.

## What you need

The phone's make and model, both IMEI numbers if known, the phone number, and where and when it was lost or stolen.
The user's name and address.
The bill or box of the phone, if it has the IMEI.

## Steps

1. Ask for the details above. If the IMEI is not known, tell the user it is on the phone's box or bill, or shown in their Google account device list.
2. Draft the police complaint text in plain words: who, what phone, IMEI, number, date, time, place, and how it was lost or stolen. Do not add facts the user did not give.
3. Tell the user to file it at the police station, or on their state police e-FIR portal if the state has one. Portals differ by state and are not checked here, so ask the state and say to confirm on the state police site.
4. Tell the user to get a copy of the complaint or FIR. The CEIR block request on Sanchar Saathi (https://www.sancharsaathi.gov.in/) needs the police complaint copy.
5. Tell the user to ask the operator to block the SIM, and to get a duplicate SIM with the `in-sim-lost-replacement` skill.
6. After the block request, tell the user the same Sanchar Saathi site is used to trace; see `in-track-lost-phone`.

## Privacy

Do not keep IMEI numbers or the user's address after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Give the draft complaint in a block the user can copy, then the next action.

## Sources

https://www.sancharsaathi.gov.in/
