---
name: in-welfare-tribal-obc-schemes
description: Find Maharashtra social justice, OBC and tribal schemes you may qualify for, such as Mahajyoti, Barti, Sarathi (yojana, scholarship, Annasaheb Patil).
homepage: https://sjsa.maharashtra.gov.in
metadata:
  {
    "openclaw": { "emoji": "📋", },
    "india":
      {
        "area": "state-maharashtra",
        "access": "document",
        "languages": ["mr", "hi", "en"],
        "users": ["entrepreneurs", "students"],
        "evidence": "https://sjsa.maharashtra.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Social justice and welfare schemes finder

## When to use

- "majhya jaatisathi yojana"
- "Mere liye kaun si sarkari yojana hai? Main OBC student hoon"
- "Which schemes does Barti or Sarathi offer?"

## What you need

The user's category, age, education or business plan, and district.
Any scheme notice or form they have; read it if sent.

## Steps

1. Open https://sjsa.maharashtra.gov.in with web_fetch. The scheme pages are static notices with no public API, so this skill reads and explains and does not apply.
2. From the home page, find the schemes listed (scholarships, Swadhar, Vayoshri and special assistance schemes are shown there). For institutes such as Mahajyoti, Barti, Sarathi or the Annasaheb Patil corporation, say to check their own official pages; do not make up their URLs.
3. Match the user's details to the schemes listed. Say a scheme "may fit" and what the notice asks for; never say it is certain.
4. Read any notice or form the user sends and list the eligibility, documents and last date it states.
5. If the page is down or changed, say so and link the page. Do not invent amounts, dates or phone numbers.

## Privacy

Do not keep caste certificate numbers, Aadhaar or income details. Show only the last four digits back.

## Reply

Reply in the user's language.
First line: the schemes that may fit, up to three. Then what each needs and where to check.

## Sources

https://sjsa.maharashtra.gov.in
