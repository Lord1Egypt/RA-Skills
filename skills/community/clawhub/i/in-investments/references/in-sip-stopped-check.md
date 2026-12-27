---
name: in-sip-stopped-check
description: Explain why a SIP failed or stopped from a bank or AMC SMS or email, and how to restart it (SIP failed, mandate, e-NACH, bounce, insufficient balance).
homepage: https://www.npci.org.in/
metadata:
  {
    "openclaw": { "emoji": "⚠️" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["gig-workers", "salaried"],
        "evidence": "https://www.5paisa.com/blog/sip-contributions-hit-record-rs32297-crore-as-5382-lakh-sips-stop-or-mature",
        "checked": "2026-12-19",
      },
  }
---

# Why did my SIP fail

## When to use

- "mera SIP fail ho gaya kyun"
- "My SIP instalment bounced, what now?"
- "SIP mandate reject ho gaya"

## What you need

The SMS, email or statement line about the failed SIP, with the fund name and date.
If the user has no message, ask for the bank statement line.

## Steps

1. Read the message and pick out the fund, date, amount and reason text.
2. Map the reason to a plain cause: low balance, mandate limit lower than the SIP amount, mandate not yet active, bank rejection, or account closed. If the message gives only a code, say it is unclear and ask the user to ask the bank.
3. Explain how e-NACH mandates work using https://www.npci.org.in/ and tell the user the limit and validity are in the mandate details on the AMC or bank app.
4. Give the fix: keep balance before the date, raise the mandate limit, or register a new mandate through the AMC app or site. Tell the user to check the AMC page for how many failed instalments end a SIP.
5. Do not promise that missed instalments can be recovered; say to ask the AMC.

## Privacy

Do not keep account numbers or mandate references after the answer.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: the key number or answer. Then the assumptions used, then the next action.

## Sources

https://www.npci.org.in/
