---
name: in-know-your-wireline-isp
description: Find which wireline broadband ISPs serve a PIN code using the Sanchar Saathi tool (broadband, fibre, ISP, PIN code, Sanchar Saathi)
homepage: https://www.sancharsaathi.gov.in/KnowYourIsp/display-isps.jsp
metadata:
  {
    "openclaw": { "emoji": "🌐", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Find wireline internet providers at my address

## When to use

- "mere area me kaunsa broadband milta hai?"
- "Which fibre ISPs serve PIN 560001?"
- The user asks you to do this on their own logged-in machine.

## What you need

The PIN code or full address where the user wants broadband.
If only a city is given, ask for the PIN code.

## Steps

1. Open https://www.sancharsaathi.gov.in/KnowYourIsp/display-isps.jsp in the browser. The page is marked beta.
2. Search by PIN code, or by address if the PIN code does not work. You can also search by ISP name if the user asks about one provider.
3. Read the list of wireline ISPs the page shows for that location. Copy the provider names exactly.
4. Tell the user the list only shows which ISPs are listed for the area. Plans, speed and installation must be checked with each ISP.
5. If the page is down, has changed, or shows a captcha or OTP, stop, say so, and ask the user to complete that part themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's full address after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.sancharsaathi.gov.in/KnowYourIsp/display-isps.jsp
