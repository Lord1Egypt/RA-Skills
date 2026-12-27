---
name: in-toll-free-directory
description: Find the right government toll-free helpline for a problem and where to verify it (helpline number, toll free, bijli, women helpline, voter helpline).
homepage: https://www.india.gov.in/
metadata:
  {
    "openclaw": { "emoji": "☎️" },
    "india":
      {
        "area": "civic-complaints",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2179780",
        "checked": "2026-12-19",
      },
  }
---

# Find the helpline number

## When to use

- "Bijli ka helpline number kya hai?"
- "Women helpline number"
- "Which helpline do I call for a voter ID problem?"

## What you need

The problem in a line, and the user's state or city.
Ask if the problem could belong to several departments (electricity, water, police, health).

## Steps

1. Decide the department for the problem. Helplines for electricity, water and similar services are run by the state or the local utility, so ask the state or city.
2. Use only numbers named in these skills or on an official page. Known from this pack: Voter Helpline 1950 (https://eci.gov.in/) and women helpline 181 (https://ncw.nic.in/).
3. For any other department, open https://www.india.gov.in/ with `web_fetch`, find the department or state portal and read the contact page. Give the number only if the page shows it.
4. If the page is down, changed or the number is not shown, give the link and say: "Check the contact page on the official site before calling."
5. For an emergency, tell the user to use the national emergency number shown on the official site rather than a number from memory, and to ask someone nearby for help.
6. Warn that a number from an unofficial search result or a message forward can be a scam. Real helplines never ask for an OTP or PIN.

## Privacy

Do not keep the user's phone number, address or complaint details.

## Reply

Answer in the user's language.
First line: the number and the department it belongs to, or "I could not confirm a number".
Then the official link where the user can verify it, and the next step.

## Sources

https://www.india.gov.in/
https://eci.gov.in/
https://ncw.nic.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2179780
