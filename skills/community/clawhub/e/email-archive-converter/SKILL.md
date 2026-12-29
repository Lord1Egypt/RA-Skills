---
name: email-archive-converter
description: Convert email archives (Gmail Takeout MBOX, Thunderbird, Apple Mail, .eml) into PDF, a CSV index for Excel and searchable HTML, with attachments saved and filters by sender, date and label.
summary: "Email archive converter: turn a Gmail Takeout MBOX, Thunderbird or Apple Mail mbox, or .eml files into PDFs, a CSV index for Excel and searchable HTML, with attachments saved."
version: "1.0.1"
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
- **Picks**: `--from-addr`, `--to-addr` (a whole address, any case, or a domain as `@example.com`), `--since`,
  `--until`, `--subject`, `--search` (subject, body, sender, forwarded emails), `--label` (Gmail). Spam and Trash are
  left out (the report says how many) unless you add `--include-spam-trash`; `--exclude-label NAME` sets other labels
  to leave out. The same email found twice (overlapping exports, a Takeout zip plus the .eml files) is kept once: same
  Message-ID, or, without one, same date, sender, subject and text.
- **Forwarded emails** attached whole (message/rfc822) are shown inside the email that forwarded them (From, Date,
  Subject, text) in the PDF, HTML and CSV `forwarded` column; their attachments are saved too.
- **Writes**: `emails.csv` (date, time_zone, from, to, cc, subject, labels, attachments, preview, Message-ID), `emails.html`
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
   what it's about and which dates, then use the filters. For "emails from X", list the senders first:
   `python scripts/email_export.py mail.mbox --out email-export --list-senders` prints each address with its count,
   display names and dates (all of them in `senders.csv`). Then pass the exact address(es) with `--from-addr`
   (repeatable), or `--from-addr @company.example` for everyone at a domain. A whole address doesn't match others
   that contain it (`tanaka@example.jp` isn't `y.tanaka@example.jp`).
3. **Convert.**
   `python scripts/email_export.py "All mail Including Spam and Trash.mbox" --out email-export --from-addr landlord@example.com --threads`
   `--pdf-per-message` gives one PDF per email (what many lawyers and insurers ask for); `--formats csv` makes only
   the spreadsheet; `--max N` keeps the newest N; `--tz Europe/London` (or `UTC+09:00`, `local`) sets the time zone.
   PDFs carry only the glyphs used. For Chinese, Japanese, Arabic, Hebrew or Hindi the script adds an installed font
   that has them; if none is installed the report says which kind to pass with `--font PATH` (a TrueType `.ttf`, or a
   `.ttc` such as `msgothic.ttc`; `PATH:1` picks the second face). CFF fonts (`NotoSansCJK*.ttc`, most `.otf`) can't
   be embedded and get a warning.
4. **Read `export-report.md`**: how many were read and exported, duplicates, emails left out as Spam/Trash, the
   time zone, the senders and labels found, and any problems (damaged messages, unsupported Outlook files). If the count looks wrong, check the filters.
5. **Hand over** the PDF(s), CSV or folder they need.

## Rules

- Never alter email text; it's a record. Summaries or timelines go in a separate file you label as yours.
- One time zone for everything: `--tz` (default UTC) is used for `--since`/`--until`, the CSV, HTML and PDF dates
  (shown with the zone), file names and the report. The CSV's `date_original` keeps each email's own Date header.
  Ask which zone the person thinks in when dates near midnight matter (deadlines, notice periods).
- An archive holds other people's messages and personal data. Export only what the person needs, and suggest
  filters rather than converting a whole account by default.
- Outlook `.pst` and `.msg` files can't be read with the standard library: point them to the Outlook or
  Thunderbird route in the guide.

## Files

- `scripts/mail_read.py`: readers for mbox, .eml, folders and zips; decoding, HTML to text, attachments.
- `scripts/email_export.py`: filters, duplicates, threads, `--list-senders` and the report.
- `scripts/mail_write.py`: time zone, attachments, CSV, HTML and PDF layout.
- `scripts/pdf_text.py`, `scripts/pdf_fonts.py`: the PDF writer (subsets a system font, adds fonts for other
  scripts, right-to-left text and joined Arabic letters; prints JPEG photos).
- `references/getting-your-email.md`: exporting from Gmail, Outlook, Apple Mail, Thunderbird and Yahoo.
- `examples/deposit_dispute/`: an invented three-email thread and its CSV and report.

## Works well with

Other skills by the same author, on Agensi:
- **WhatsApp Chat Export to PDF, HTML and CSV**: the same treatment for chats.
- **Kindle Highlights Exporter: Markdown, Obsidian and Notion**: for keeping reading notes.
