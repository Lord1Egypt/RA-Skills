---
name: in-uan-find
description: Recover a forgotten UAN or PF member ID from a payslip, PF SMS or the EPFO member portal (UAN number bhool gaya, Know your UAN, EPF)
homepage: https://unifiedportal-mem.epfindia.gov.in/memberinterface/
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "employment-labour",
        "access": "browser_login",
        "languages": ["hi","en"],
        "users": ["low-literacy users","salaried"],
        "evidence": "https://www.businesstoday.in/personal-finance/story/epfo-uan-services-go-mobile-generate-activate-and-authenticate-your-account-on-umang-553528-2026-09-07",
        "checked": "2026-12-19",
      },
  }
---

# Find a forgotten UAN

## When to use

- "UAN number bhool gaya"
- "Mera PF number kaise pata kare?"
- "Find my UAN from my payslip"

## What you need

Any one of: a payslip, a PF SMS or passbook message, an offer letter, or the user's mobile number linked to PF. For the portal route the user must be at this machine and type OTPs and captchas.

## Steps

1. First ask for a payslip or a PF SMS and look for a 12-digit number labelled UAN. If found, give back only the last four digits and tell the user where the full number is.
2. If not found, open https://unifiedportal-mem.epfindia.gov.in/memberinterface/ in the OpenClaw browser and go to the Know your UAN option.
3. Fill the fields the page asks for, such as the mobile number and captcha, using only what the user gave you. Ask the user to type the captcha and the OTP.
4. Show the user the UAN the page returns. If it shows nothing, say that the number may not be linked and suggest asking the employer's HR to share it.
5. If the page is down or has changed, link it and say that EPFO services have also moved to the UMANG app (https://web.umang.gov.in/); ask the user to check there. Use `in-uan-activate` if the UAN is not active.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the UAN in files or memory; the UAN links to the user's PF account. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the UAN's last four digits, or that you could not find it. Then the next action.

## Sources

https://unifiedportal-mem.epfindia.gov.in/memberinterface/
https://web.umang.gov.in/
https://www.businesstoday.in/personal-finance/story/epfo-uan-services-go-mobile-generate-activate-and-authenticate-your-account-on-umang-553528-2026-09-07
