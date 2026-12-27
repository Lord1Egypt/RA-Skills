---
name: csv-to-vcf-contacts-converter
description: Convert contacts between CSV, Excel and VCF (vCard) for iPhone, Google, Outlook and Android, both ways, offline, without losing a field. Fixes phone numbers and splits big files.
summary: "Convert contacts from CSV or Excel to VCF (vCard) for iPhone, Android, Google and Outlook, or VCF back to Excel, offline and without losing a field."
version: "1.0.1"
license: MIT
tags: ["contacts", "productivity", "small-business", "personal", "vcard", "file-conversion"]
keywords: ["csv to vcf", "vcf to csv", "excel to vcf", "vcf to excel", "vcard converter", "import contacts to iphone", "contacts csv to vcard", "google contacts csv", "outlook contacts csv", "convert contacts", "xlsx to vcf", "vcf 2.1"]
use_cases:
  - "Put a customer list from Excel onto an iPhone or Android phone"
  - "Open the contacts exported from an iPhone (.vcf) in Excel"
  - "Move contacts from Outlook to Google Contacts or iCloud"
  - "Import a mailing list or sign-up sheet into Gmail contacts"
  - "Convert a big contacts file into parts Google Contacts will accept"
---

# CSV to VCF contacts converter

Turns a spreadsheet of contacts into a vCard (.vcf) file a phone or mail app can import, and turns a .vcf back
into a spreadsheet. Runs offline with the standard library; nothing is uploaded.

- **Reads**: CSV, TSV and Excel's "Unicode text" (any encoding: UTF-8, UTF-16, Windows-1252), .xlsx, a pasted
  list with no header row ("Jane Doe <jane@example.com>, 555-0100"), Google Contacts CSV, Outlook CSV, and vCard
  2.1, 3.0 and 4.0 (iPhone, iCloud, Android, Samsung, older Nokia exports).
- **Writes**: vCard 3.0 (the one iPhone, iCloud, Android, Google and Outlook all import), vCard 4.0, vCard 2.1
  (older phones), Google CSV, Outlook CSV, or .xlsx with every cell as text.
- **Fixes on the way**: reads columns it has never seen by their names ("Mobile", "Landline", "Customer", "Town",
  "Postcode"), splits "Smith, Anna" into first and last name, files businesses under the company name, puts every
  number in international form if asked (07700 900123 -> +447700900123), and splits files for Google's 3,000-
  contacts-per-import limit.
- **Checks**: re-reads its own output and confirms every name, email address and phone number made it across. It
  flags what Excel broke (numbers turned into 4.47701E+11, leading zeros dropped) and anything that can't fit.

Use it when someone wants to get contacts from Excel or a customer list onto a phone, move contacts between
Google, iPhone and Outlook, or open a .vcf file in Excel. To find and merge duplicates as well, use the Merge
Duplicate Contacts skill on the result.

## Steps

1. **Get the files.** Ask for the export if they only describe it; `references/import-guide.md` says how to export
   from each app and how to save a spreadsheet as CSV.
2. **Check how it will be read** (spreadsheets):
   ```bash
   python3 scripts/convert_contacts.py customers.xlsx --inspect
   ```
   It says which layout it found (Google, Outlook or a plain spreadsheet), lists each column and what it will
   become, and shows the first five contacts. If a column is read wrongly, fix it with `--map "Column=field"` (fields: name, first, last, middle, nickname, email, phone, mobile, home phone,
   work phone, company, title, department, street, city, region, postcode, country, note, birthday, website,
   tags, or skip). Columns it doesn't recognise go into the contact's notes, so nothing is dropped. If the person
   will text or WhatsApp the contacts and the phone column isn't called Mobile, map it: `--map "Phone=mobile"`,
   so the phone labels the numbers as mobiles.
3. **Convert**:
   ```bash
   python3 scripts/convert_contacts.py customers.csv --to vcf --out contacts.vcf --country GB
   python3 scripts/convert_contacts.py iphone.vcf --to xlsx --out contacts.xlsx
   python3 scripts/convert_contacts.py a.vcf b.csv --to google --out google.csv --split 3000
   ```
   - `--to`: vcf (3.0), vcf4, vcf21, google (or csv), outlook, xlsx. Pick by where the file is going: see the
     table below.
   - `--country`: the country for numbers written without a country code. Ask if the numbers are local.
   - `--phones international`: rewrite every number as +<code>... (good when moving to a new phone or country).
   - `--split N`: files of at most N contacts (Google: 3,000 per import). `--no-photos` for smaller files.
   - `--sheet NAME` for an Excel workbook whose contacts aren't on the first sheet.
4. **Read the report** (`<output>-report.md`, also printed) and tell the person: how many contacts, the first line
   under "Check" ("Nothing lost", or what didn't carry over), and anything under "To check" in plain words. Exit
   code 1 means something didn't carry over: look at the report before handing the file over. When the report
   says numbers lost their leading 0 or their +, or have no country code and the person may dial from abroad,
   convert again with `--phones international --country XX`.
5. **Tell them how to import it**, from `references/import-guide.md`, for the app they named.

| Going to | Use |
|---|---|
| iPhone, iPad, Mac, iCloud | `--to vcf` |
| Android, Samsung, Google Contacts, Gmail | `--to vcf` (or `--to google` for Google Contacts on a computer) |
| Outlook (new or classic), Outlook.com | `--to outlook`; Outlook on Windows also opens a .vcf one contact at a time |
| An old phone, a car kit, a feature phone | `--to vcf21` |
| Excel, a CRM, a mailing tool | `--to xlsx` or `--to google` |
| Newer apps that ask for vCard 4.0 | `--to vcf4` |

## What the report means

- **Columns**: each spreadsheet column and what it became. "kept in Notes" means no contact field fits; the value
  is in the contact's notes as "Column: value".
- **Nothing lost**: every name, email address and phone number of the input is in the output (phone numbers are
  compared by their digits, so reformatting doesn't count as a change).
- **To check**: numbers Excel damaged (a leading 0 or + dropped, which `--phones international` repairs; or
  4.47701E+11, whose last digits may be gone: export the column as text and convert again), numbers too short to
  dial, emails that look broken, numbers left without a country code.
- **The Excel output** has a Name column, then the Google Contacts columns (First Name, E-mail 1 - Value, Phone
  1 - Label...), so the same sheet can be edited and converted back or imported into Google.
- **Outlook**: Outlook's CSV has room for 3 emails and one phone of each type; extras go into Notes and are listed.
- **Photos** stay in vCard output; a spreadsheet can't hold them, so the report counts them.

## Limits

- Converts files; it doesn't connect to an account. The person exports and imports (the guide covers both).
- It doesn't merge duplicates: the same person in two input files comes out twice. Use Merge Duplicate Contacts.
- Column names are matched in English. For other languages, use `--map` (the inspect step shows what to map).
- Fax and pager types survive vCard and Google CSV, but a plain spreadsheet column only knows mobile, home and work.

## Works well with

Other skills by the same author, on Agensi:
- **Merge Duplicate Contacts: VCF and CSV for Google and iPhone**: when the converted list has the same people twice (two phones, Gmail and iCloud).
- **Schedule to Calendar: PDF, Photo or Spreadsheet to ICS**: for the calendar side: a timetable, rota or booking email as events to import.
