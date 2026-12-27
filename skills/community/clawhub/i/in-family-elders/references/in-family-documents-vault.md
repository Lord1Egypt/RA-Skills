---
name: in-family-documents-vault
description: Organise family ID, certificates and property papers in a local store and warn before expiry (document vault, Aadhaar copy, DigiLocker, expiry).
metadata:
  {
    "openclaw": { "emoji": "🗂️" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["families", "elders"],
        "evidence": "https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Family document vault

## When to use

- "Aadhaar ki photo dhundo"
- "Show me Mummy's passport and when it expires"
- The user sends a photo or PDF of an ID, certificate or property paper to file.

## What you need

The document as a photo or PDF, whose it is (which family member), and the type (ID, certificate, property, insurance).
If the owner or type is unclear, ask once.

## Steps

1. Read the document and note its type, the owner's name, the issuing body and any expiry or renewal date.
2. Save it only in the local encrypted store the user has set up for OpenClaw. If no encrypted store exists, tell the user and ask before saving anything.
3. Record an index line: owner, type, file label, expiry date. Do not copy the full ID number into the index.
4. If there is an expiry date, offer a reminder 60 days and 15 days before it. Create reminders only after the user says yes.
5. To find a document, search the index by owner and type, then return the file. If more than one matches, list them and ask which.
6. DigiLocker is a partner service; do not log in to it or pretend to fetch from it. If the user wants a government copy, point them to the official DigiLocker site and let them download it themselves.

## Privacy

Keep only the index and the files the user agreed to store, in the encrypted store.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: what was found or saved and for whom.
Then the expiry date, then the next action, for example "Set a reminder?".

## Sources

https://www.iipsindia.ac.in/sites/default/files/other_files/LASI_W1_Elderly_India.pdf
