---
name: kindle-highlights-exporter
description: Export Kindle highlights and notes from My Clippings.txt or the Kindle app to Markdown for Obsidian, a Notion or Readwise CSV and JSON, with duplicates cleaned up.
summary: "Kindle highlights export: turn My Clippings.txt or a Kindle app notebook into Markdown notes for Obsidian, a Notion or Readwise CSV and JSON, with duplicate highlights cleaned up."
version: "1.0.1"
license: MIT
tags: ["productivity", "personal", "notes", "reading", "obsidian", "data"]
keywords: ["kindle highlights export", "my clippings txt", "kindle to obsidian", "kindle to notion", "kindle notes", "readwise csv", "kindle highlights markdown", "export kindle notebook", "book notes", "kindle clippings"]
use_cases:
  - "Export all my Kindle highlights to Obsidian, one note per book"
  - "Turn My Clippings.txt into a Notion database of highlights"
  - "Get the highlights and notes from one book into Markdown"
  - "Clean up duplicate highlights in my Kindle clippings file"
  - "Back up Kindle highlights before resetting or selling a Kindle"
---

# Kindle highlights exporter

Turns a Kindle's `My Clippings.txt` file, or the HTML notebook the Kindle app emails you, into tidy files you can
keep: one Markdown note per book, one file with everything, a CSV and JSON. Runs offline with the standard
library; nothing is uploaded.

- **Reads**: `My Clippings.txt` from any Kindle (old and new layouts, UTF-8 or UTF-16, English, German, French,
  Spanish, Italian, Portuguese, Dutch, Polish and Russian entry lines) and the Kindle app's "Export notes" HTML
  (iPhone, iPad, Android, Mac, PC), which carries highlight colours and works for books past the clipping limit.
- **Cleans**: Kindle keeps every version of a highlight you extend or trim, and repeats highlights you make twice.
  The skill keeps the newest version (latest date, whether it was extended or trimmed; between undated copies, the
  one from the file given last), drops exact repeats and bookmarks, and attaches each note to the highlight it was
  written on (in PDFs and sideloaded documents, which have pages but no locations, to the highlight on that page).
  The same book from clippings and an app export is one book even when the author is written "Dupont, Amélie" in
  one and "Amélie Dupont" in the other.
- **Writes**: `books/<Title - Author>.md` with Obsidian frontmatter (title, author, count, last date, tags),
  `all-highlights.md`, `highlights.csv` (Readwise's columns Highlight, Title, Author, URL, Note, Location, Date, then
  Page, Type and Color; a note on no highlight is its own row with its text under Highlight and Type `note`;
  Notion imports it as a database),
  `highlights.json` and `export-report.md` (books, counts, what was cleaned, anything unreadable).

Use it when someone wants their Kindle highlights in Obsidian, Notion, Readwise, Logseq, a Word document or a
spreadsheet, wants to back them up, or wants the highlights of one book.

## Steps

1. **Get the file.** If they only describe their Kindle, tell them how to get it (`references/getting-your-highlights.md`):
   plug the Kindle into a computer and copy `documents/My Clippings.txt`, or in the Kindle app open the book's
   notebook and choose Export notes. Sideloaded books are only in `My Clippings.txt`; books bought from Amazon are in
   both.
2. **See what's in it** (optional, quick):
   `python scripts/kindle_export.py "My Clippings.txt" --list`
3. **Export.**
   `python scripts/kindle_export.py "My Clippings.txt" [notebook.html ...] --out kindle-highlights`
   Options: `--book TEXT` (repeatable; matches title or author), `--since YYYY-MM-DD`. Pass several files to combine a
   Kindle's clippings with app exports; the same highlight from both is kept once.
4. **Read `export-report.md`** and pass on what matters:
   - **Clipping limit reached**: the publisher caps how much can be clipped, so the Kindle saved a placeholder
     instead of the text. Those highlights are still in the Kindle app's notebook; an HTML export from there has them.
   - **Problems reading the input**: usually a damaged entry; name the book and move on.
   - **Dates**: clippings whose date line couldn't be read, and undated entries `--since` left out.
5. **Hand over** the folder or the file they asked for, and say where each one goes
   (`references/getting-your-highlights.md` covers Obsidian, Notion, Readwise, Logseq and Word).

## Rules

- Highlights are the reader's text; never rewrite, summarise or "fix" them in the files. If they ask for a summary
  or themes, write that separately and say it's yours.
- Keep notes with their highlight. A note that sits on no highlight stays on its own, in location order.
- `--since` leaves out undated entries (Kindle app notebook HTML has no dates; a few clippings have a date line the
  tool can't read); the report says how many of each.
- Readwise imports every CSV row as a highlight, standalone notes included. If Readwise rejects the extra Page, Type
  and Color columns, delete them; if standalone notes shouldn't go in, filter Type `note` out first.
- Don't guess an author that isn't in the file. "Doe, Jane" is shown as "Jane Doe"; anything else is kept as written.

## Files

- `scripts/clippings.py`: readers for My Clippings.txt (dates and locations in many languages) and notebook HTML.
- `scripts/kindle_export.py`: cleaning, filters and the Markdown, CSV, JSON and report writers.
- `references/getting-your-highlights.md`: where the files are on each device, and how to import into each app.
- `examples/three_books/`: an invented clippings file and the export it produces.

## Works well with

Other skills by the same author, on Agensi:
- **Email Archive Converter: MBOX and EML to PDF, CSV and HTML**: for keeping old email the same way.
- **WhatsApp Chat Export to PDF, HTML and CSV**: for keeping chats.
