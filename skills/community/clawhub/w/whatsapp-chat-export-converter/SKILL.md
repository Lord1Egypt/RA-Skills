---
name: whatsapp-chat-export-converter
description: Convert a WhatsApp chat export from iPhone or Android into a readable PDF and HTML page with photos, a CSV for Excel, Markdown and JSON, with a SHA-256 fingerprint of the export.
summary: "WhatsApp chat export converter: turn an iPhone or Android chat export into a PDF with photos, a chat-style HTML page, a CSV for Excel, Markdown and JSON, offline."
version: "1.0.2"
license: MIT
tags: ["productivity", "personal", "file-conversion", "pdf", "data", "legal"]
keywords: ["whatsapp chat to pdf", "export whatsapp chat", "whatsapp chat export", "whatsapp to csv", "print whatsapp chat", "whatsapp chat html", "whatsapp evidence", "whatsapp group chat", "_chat.txt", "whatsapp backup"]
use_cases:
  - "Turn a WhatsApp chat export into a PDF with the photos in it"
  - "Print a WhatsApp conversation for a lawyer, landlord or insurer"
  - "Open a WhatsApp group chat in Excel to search and count messages"
  - "Keep a family group's messages and photos as a web page"
  - "Export only one person's messages between two dates"
---

# WhatsApp chat export converter

Turns the file WhatsApp's "Export chat" makes into something people can read, print, search and keep: an HTML
page that looks like the chat (photos, voice notes and videos playable), a PDF with photos in place, a CSV with
one row per message, Markdown and JSON. Runs offline with the standard library; nothing is uploaded.

- **Reads**: the export `.zip` (with or without media), the unzipped folder, or the bare `.txt`; iPhone and Android
  layouts; any date format (day/month, month/day, year first, 2- or 4-digit years, 12- or 24-hour clocks, dots or
  slashes); English, German, Spanish, French, Portuguese, Italian and Dutch system lines and attachment markers.
- **Understands**: multi-line messages, group events (joined, left, renamed), deleted and edited messages, media
  left out by "Without media", view-once media (Android's "null", shown as `[view-once media]`), and attachments by
  name (photos, videos, voice notes, documents, contact cards).
- **Writes**: `<chat>.html` (bubbles, your messages on the right with `--me`, day headings, media saved to `media/`
  or embedded with `--embed`), `<chat>.pdf` (JPEG photos printed; PNG, WebP and HEIC appear as `[photo: name]` labels; page numbers), `<chat>.csv`, `<chat>.md`, `<chat>.json`
  and `export-report.md` (participants and counts, date range, attachments found and missing, SHA-256 of the export).

Use it when someone wants to print or archive a chat, keep a family group's photos and messages, give a chat to a
lawyer, landlord, employer or insurer, search or count messages in Excel, or move a chat into notes.

## Steps

1. **Get the export.** If they only describe it, give the steps from `references/exporting.md` (Chat, contact or
   group name, Export chat, Attach media). Ask for the whole `.zip` so photos come through.
2. **Convert.**
   `python scripts/chat_export.py "WhatsApp Chat - Name.zip" --out chat-export --me "Their name"`
   Filters: `--from YYYY-MM-DD`, `--to YYYY-MM-DD`, `--sender NAME` (repeatable; the whole name, any case, so
   "Ana" doesn't pick up "Anabel"; add `--sender-partial` to match part of a name). Formats: `--formats pdf,csv`.
   `--embed` makes one self-contained HTML file. `--font PATH` picks the PDF font (for scripts like Chinese,
   Japanese, Arabic or Hindi, point it at a font that covers them, e.g. a Noto font).
3. **Check `export-report.md`** before handing anything over:
   - **Date order guessed**: if no day in the file is above 12, day/month vs month/day can't be told apart for sure.
     The order that keeps messages in time order is used; if both do, a 12-hour AM/PM clock means month/day (US
     phones), a 24-hour clock day/month. Check a message whose date they know; rerun with `--date-order dmy` or
     `mdy` if it's wrong.
   - **Attachments not in the export**: they exported "Without media" or the files are missing from the folder.
   - **Characters replaced in the PDF**: the font lacks them (often emoji); the HTML shows everything.
4. **Hand over** what they asked for. For printing, the PDF is ready; the HTML also prints well from a browser.

## Rules

- Never change, translate or tidy message text; it's a record. Summaries or timelines go in a separate file you
  label as yours.
- For legal or official use, say plainly: an export is a copy, not a certified record. Keep the original `.zip`
  untouched; the report's SHA-256 shows later that it wasn't altered. Exports carry no read receipts or call logs.
- The chat contains other people's messages and photos. Only share what the person asks for, and suggest the
  `--from/--to/--sender` filters when only part of the chat is needed.
- Exports are capped. WhatsApp's help pages give no figure, but caps of about 10,000 recent messages with media and
  40,000 without are widely reported. If the first message is later than expected, that's why; export again
  without media for the full text.

## Files

- `scripts/chat_parse.py`: reads exports (zip, folder, txt), works out the date order, finds senders, system lines,
  attachments, deleted and edited messages.
- `scripts/chat_export.py`: filters, writers (HTML, PDF, CSV, Markdown, JSON) and the report.
- `scripts/pdf_text.py`: the PDF writer (embeds a system font; prints photos).
- `references/exporting.md`: how to export on iPhone and Android, size limits, and notes for evidence use.
- `examples/family_group/`: an invented iPhone group chat and its outputs.

## Works well with

Other skills by the same author, on Agensi:
- **Email Archive Converter: MBOX and EML to PDF, CSV and HTML**: the same treatment for an email archive.
- **Kindle Highlights Exporter: Markdown, Obsidian and Notion**: for keeping reading notes.
