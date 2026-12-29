---
name: goodreads-storygraph-converter
description: Move a reading library between Goodreads, StoryGraph and other book trackers, merge exports, and turn it into Excel, CSV and Obsidian notes with reading stats by year, offline.
summary: "Goodreads to StoryGraph converter: move your library between book trackers, merge exports, and get Excel, CSV and Obsidian notes with reading stats by year, offline."
version: "1.0.1"
license: MIT
tags: ["personal", "file-conversion", "data", "productivity", "reading", "obsidian"]
keywords: ["goodreads to storygraph", "storygraph to goodreads", "goodreads export", "goodreads csv", "storygraph export", "goodreads library to excel", "reading stats", "obsidian book notes", "import goodreads library", "book tracker export"]
use_cases:
  - "Move my Goodreads library to StoryGraph"
  - "Move my StoryGraph books back to Goodreads or another tracker"
  - "Merge my Goodreads and StoryGraph libraries into one list"
  - "Turn my Goodreads export into Obsidian book notes"
  - "See how many books and pages I read each year"
---

# Goodreads to StoryGraph converter, library spreadsheet and reading stats

Book trackers export CSVs that don't quite fit each other: Goodreads wraps ISBNs as `="..."` and uses whole stars,
StoryGraph uses quarter stars, a "did-not-finish" status, date ranges and ASINs in the ISBN column, and other apps
name every column differently. This skill reads them all into one library and writes what the person needs.
Standard library only; nothing is uploaded.

- **Reads**: Goodreads "Export Library" (`goodreads_library_export.csv`), StoryGraph's export, and other CSV or
  tab-separated lists with title and author columns (Libib, LibraryThing, Calibre catalogs, spreadsheets; a file
  with any rating above 5 is on a 0-10 scale and all its ratings are halved). Translators, illustrators and other
  contributors marked "(Translator)" and so on aren't authors. Several files at once are merged: one record per
  book, matched by ISBN-13 or by the full title (series number included) and author surname; "Title" in one file
  matches "Title (Series, #1)" in another only when that is the only numbered form. Two rows of one file are never
  merged. The first file wins on conflicts (the report lists them), empty fields are filled from the others, and
  every read date from every file is kept.
- **Writes**:
  - `goodreads-import.csv` in the Goodreads export layout, which Goodreads, StoryGraph and most other trackers
    import. Clean ISBN-10 and ISBN-13 (each made from the other when missing), whole-star ratings (`--rating round`
    or `floor`; `half` writes 3.5, which Goodreads can't import as it only has whole stars), a date added for every book (StoryGraph requires one), and statuses as exclusive shelves.
  - `library.csv` and `library.xlsx` (Books, By year, Authors) keeping exact ratings, every read date and whole
    reviews (an Excel cell holds 32,767 characters; a longer review is cut in the workbook only, and the report
    says which).
  - `notes/` with `--notes`: one Markdown note per book with YAML properties (author, ISBN, status, rating,
    dates, pages, tags) and the review, ready for an Obsidian vault. Re-running into the same `--out` replaces
    them; two books with the same title get "Title (2)".
  - `report.md`: books by status, books, pages and average rating per year (a book counts in every year it was
    read), most-read authors, longest book, notes on merges, rounding, missing ISBNs and read books without page
    counts, and up to 20 ratings, statuses or read dates that differed between files.

## Steps

1. **Get the export.** Goodreads (desktop site): My Books, Import and export, **Export Library**, then the download
   link. StoryGraph: Manage Account, **Export StoryGraph Library**; the file comes by email. Other apps: see
   `references/exports.md`.
2. **Convert.**
   `python scripts/books_convert.py goodreads_library_export.csv --out books --notes`
   - StoryGraph to Goodreads: pass the StoryGraph file; choose how part stars become whole ones with `--rating`.
   - Merge two trackers: pass both files, the one to trust first.
   - Only some books: `--status read` (or `to-read`, `currently-reading`, `did-not-finish`).
3. **Read `report.md`** and point out rounded ratings, books without ISBNs (trackers may match a different edition),
   filled-in dates added, differences between files and read books without page counts (StoryGraph's export has
   none, so pages per year are low).
4. **Import** `goodreads-import.csv` where they're going (StoryGraph: Manage Account, Import Goodreads library), or
   copy `notes/` into their vault.

## Rules

- Never change titles, authors or reviews; they're the person's record. Tidy-ups go in a separate list for them.
- Don't invent ISBNs, pages or dates. A missing date added gets the export date (or `--today`), and the report says
  how many.
- Reviews can be private; ask before putting them anywhere shared.

## Files

- `scripts/books_convert.py`: the command; Goodreads-format file, library CSV and workbook, notes, stats report.
- `scripts/books_read.py`: readers for each export, ISBN checks and conversion, status mapping, merging.
- `scripts/xlsx_out.py`: writes the Excel file.
- `references/exports.md`: exporting from Goodreads, StoryGraph and others, and what moves between them.
- `examples/two_trackers/`: invented Goodreads and StoryGraph exports and the merged result.

## Works well with

Other skills by the same author, on Agensi:
- **Kindle Highlights Exporter: Markdown, Obsidian and Notion**: highlights and notes for the same books.
- **Bookmarks Merger: Combine and Clean Chrome, Firefox, Safari**: another library to tidy.
