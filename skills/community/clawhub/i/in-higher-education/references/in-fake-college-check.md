---
name: in-fake-college-check
description: Check if a university is UGC-listed and a course AICTE or NMC approved before paying fees (fake university, UGC approved, AICTE, NMC).
homepage: https://facilities.aicte-india.org/dashboard
metadata:
  {
    "openclaw": { "emoji": "🛡️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "rural", "students"],
        "evidence": "https://www.ugc.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Fake university and college check

## When to use

- "Kya ye university UGC approved hai?"
- "Is this college AICTE approved?"
- "MBBS college NMC se recognised hai?"

## What you need

The institution's full name, city, state, the course and the year, and any brochure or letter that claims approval. Ask for what is missing.

## Steps

1. For a university, open https://www.ugc.gov.in/ in the browser and search the UGC list of universities and the list of fake universities. Note the exact name and state.
2. For a technical course like BTech, BE, MBA or MCA, open https://facilities.aicte-india.org/dashboard and search the institute and the course for the year.
3. For medical courses, open https://www.nmc.org.in/ and look for the college in its list of recognised or permitted colleges.
4. Report what you found: listed or not, name match, course and year. Look at names that are almost the same as a real one.
5. If not found, do not say fake. Say "not found on the official list", and ask the user to check with the regulator before paying.
6. Tell the user not to pay a fee in cash or to a personal account.
7. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves. Do not solve or bypass it.
8. If the site is down, slow or shows an error, say so, try at most twice more, and suggest the user try later.
9. If the page looks different from these steps, describe what you see and point the user to the linked official page. Do not guess field names.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the user's payment receipts.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://www.ugc.gov.in/
https://facilities.aicte-india.org/dashboard
https://www.nmc.org.in/
