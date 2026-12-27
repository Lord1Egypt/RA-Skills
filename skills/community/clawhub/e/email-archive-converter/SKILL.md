---
name: email-archive-converter
description: Convert email archives (Gmail Takeout MBOX, Thunderbird, Apple Mail, .eml) into PDF, a CSV index for Excel and searchable HTML, with attachments saved and filters by sender, date and label.
summary: "Email archive converter: turn a Gmail Takeout MBOX, Thunderbird or Apple Mail mbox, or .eml files into PDFs, a CSV index for Excel and searchable HTML, with attachments saved."
version: "1.0.0"
license: MIT
tags: ["productivity", "personal", "file-conversion", "pdf", "email", "legal"]
keywords: ["mbox to pdf", "eml to pdf", "mbox to csv", "gmail takeout mbox", "export emails to pdf", "mbox viewer", "email to excel", "save emails as pdf", "thunderbird mbox", "email archive"]
use_cases:
  - "Save all emails with my landlord as PDFs for a dispute"
  - "Open a Google Takeout mbox file and read it"
  - "Make a spreadsheet of every email from one company"
  - "Get all the attachments out of an email archive"
  - "Convert a folder of .eml files into one searchable file"
---

# Email archive converter

Turns a mailbox export into files people can read, print, search and hand over: a CSV with one row per email, one
HTML file with every email (or every conversation), a PDF (one file, or one per email), the attachments in a
folder, and a report. Runs offline with the standard library; nothing is uploaded.

- **Reads**: Gmail's Google Takeout `.mbox` (with its labels), Thunderbird and Apple Mail mbox files, single `.eml`
  files, folders of them, and `.zip` files holding either. Encoded names and subjects in any language, HTML-only
  emails (converted to text, links kept), attachments and inline images.
- **Picks**: `--from-addr`, `--to-addr`, `--since`, `--until`, `--subject`, `--search` (subject, body, sender),
  `--label` (Gmail). Spam and Trash are left out unless asked for. The same email found twice (overlapping exports,
  a Takeout zip plus the .eml files) is kept once.
- **Writes**: `emails.csv` (date, from, to, cc, subject, labels, attachments, preview, Message-ID), `emails.html`
  (contents list, then each email), `emails.pdf` or `pdf/<date> <subject>.pdf` per email (photos printed),
  `attachments/` (named by date and subject, identical files saved once) and `export-report.md` (counts, dates,
  top senders, labels, problems).

Use it when someone needs emails as PDFs (for a dispute, a claim, a tenancy, an employment case, an audit), wants
to keep or search an old account they're closing, needs a spreadsheet of emails with one person or company, or
wants all the attachments out of a mailbox.

## Steps

1. **Get the archive.** If they only describe it, give the steps from `references/getting-your-email.md` (Gmail:
   Google Takeout, Mail, MBOX; Outlook: save as .eml or go through Thunderbird; Apple Mail: Export Mailbox).
2. **Narrow it first** when the archive is big: a whole Gmail account can be tens of thousands of emails. Ask who or
   what it's about and which dates, then use the filters.
3. **Convert.**
   `python scripts/email_export.py "All mail Including Spam and Trash.mbox" --out email-export --from-addr landlord@example.com --threads`
   `--pdf-per-message` gives one PDF per email (what many lawyers and insurers ask for); `--formats csv` makes only
   the spreadsheet; `--max N` keeps the newest N; `--font PATH` picks the PDF font for scripts like Chinese or Arabic.
4. **Read `export-report.md`**: how many were read and exported, duplicates, the senders and labels found, and any
   problems (damaged messages, unsupported Outlook files). If the count looks wrong, check the filters.
5. **Hand over** the PDF(s), CSV or folder they need.

## Rules

- Never alter email text; it's a record. Summaries or timelines go in a separate file you label as yours.
- Times are shown in the computer's time zone; the CSV's `date_original` column keeps each email's own Date header.
  Say so if times will be compared across countries.
- An archive holds other people's messages and personal data. Export only what the person needs, and suggest
  filters rather than converting a whole account by default.
- Outlook `.pst` and `.msg` files can't be read with the standard library: point them to the Outlook or
  Thunderbird route in the guide.

## Files

- `scripts/mail_read.py`: readers for mbox, .eml, folders and zips; decoding, HTML to text, attachments.
- `scripts/email_export.py`: filters, threads, CSV, HTML, PDF and attachment writers, and the report.
- `scripts/pdf_text.py`: the PDF writer (embeds a system font; prints JPEG photos).
- `references/getting-your-email.md`: exporting from Gmail, Outlook, Apple Mail, Thunderbird and Yahoo.
- `examples/deposit_dispute/`: an invented three-email thread and its CSV and report.

## Works well with

Other skills by the same author, on Agensi:
- **WhatsApp Chat Export to PDF, HTML and CSV**: the same treatment for chats.
- **Kindle Highlights Exporter: Markdown, Obsidian and Notion**: for keeping reading notes.
