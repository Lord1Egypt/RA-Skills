---
name: merge-duplicate-contacts
description: Merge duplicate contacts from Google, iPhone, Outlook and Android exports (vCard .vcf or CSV) into one clean address book, without losing any email, phone or note.
summary: "Merge duplicate contacts from Google, iPhone, Outlook and Android exports (vCard .vcf or CSV) into one clean address book, without losing a single email, phone number or note."
version: "1.0.3"
license: MIT
tags: ["contacts", "productivity", "small-business", "personal", "vcard", "crm"]
keywords: ["merge duplicate contacts", "remove duplicate contacts", "vcf duplicate remover", "vcard merge", "google contacts duplicates", "iphone duplicate contacts", "outlook contacts csv", "icloud contacts", "clean contact list", "dedupe csv", "address book cleanup", "android contacts vcf", "combine contact lists", "crm import cleanup"]
use_cases:
  - "Merge the duplicates left after switching from Android to iPhone, or syncing Google with iCloud"
  - "Combine a work Outlook list and a personal Google list into one address book"
  - "Clean a customer or member list (CSV) before importing it into a CRM or mailing tool"
  - "Remove duplicate contacts from a VCF file that won't import cleanly"
  - "Check that a cleaned contacts file kept every email, phone number and note from the originals"
---

# Merge Duplicate Contacts

For anyone whose address book has the same people two or three times: after switching phones, syncing Google
with iCloud or Outlook, combining a work and a personal list, or importing a sign-up sheet. Small businesses use
it to clean a customer list before importing it into a CRM or mailing tool. You run the scripts on the exported
files; they merge what is clearly the same person, set aside what only might be, and prove nothing was lost.

Scripts (Python 3.9+, standard library only):
- `scripts/dedupe_contacts.py`: reads every export, finds duplicates, merges, writes the clean `.vcf` (and
  Google or Outlook CSV), a review report and `decisions.json` for the pairs the person must decide.
- `scripts/check_contacts.py`: checks a contacts file will import, lists it, and with `--against` confirms
  every email, phone, address, website and note from the originals is in it.

## 1. Get the exports

Ask which apps the contacts live in and help export them (`references/export-and-import.md`). Any mix works:
vCard 2.1, 3.0 and 4.0 (iPhone, iCloud, Android, Samsung, Google, Outlook) and CSV (Google Contacts, Outlook,
or any spreadsheet with name, email and phone columns; other columns are kept in the note). Ask which country
the person's numbers are from: `07700 900123` only matches `+44 7700 900123` when the script knows it's GB.

## 2. Find and merge

```bash
python3 scripts/dedupe_contacts.py google.csv iphone.vcf outlook.csv --country GB --out merged.vcf [--csv google]
```
It merges automatically only when it's safe: the same email or phone AND names that fit (the same name, a
nickname like Bob/Robert, an initial, a near-identical spelling, accents or not). It keeps the fullest form of the
name, puts short forms in the nickname, combines every email, phone, address, website, note and label, keeps the
best photo, and writes any conflict (a second birthday, another company) into the note so nothing is dropped.

It never merges these on its own; they go to "To decide" in the review report:
- a shared phone with different names (a family landline, a shared office line),
- a company card and a person sharing a number or email, or a shared mailbox such as info@ or sales@,
- the same name with nothing else in common (two John Smiths),
- similar names with nothing in common (Jonathan / Jonathon Pryce).

## 3. Let the person decide

Show the "To decide" table from `merged-review.md`, one line per pair, and ask which are the same person. Set
each pair's `decision` in `decisions.json` to `merge` or `keep_apart`, then run again with
`--decisions decisions.json`. Don't decide for them: if they aren't there, leave pairs apart and say so.

## 4. Check and hand over

```bash
python3 scripts/check_contacts.py merged.vcf --against google.csv iphone.vcf outlook.csv --country GB
```
It must print VALID and "Nothing lost". Give the person the merged file, the review report (what was merged and
why), and the import steps for their app from `references/export-and-import.md`. Importing a file **adds** to
an address book; it doesn't remove the old copies. So the steps there start with a backup export, then replace
the old contacts. Say this plainly, and never tell them to delete anything before the backup exists.

Merge rules, the `decisions.json` format and what goes into notes: `references/rules.md`.

## Works well with

Other skills by the same author, on Agensi:
- **CSV to VCF Converter: Contacts for iPhone, Google, Outlook**: to change a contact list's format only (Excel to VCF, VCF to Excel, Google to Outlook).
- **Schedule to Calendar: PDF, Photo or Spreadsheet to ICS**: for the calendar side: a timetable, rota or booking email as events to import.
