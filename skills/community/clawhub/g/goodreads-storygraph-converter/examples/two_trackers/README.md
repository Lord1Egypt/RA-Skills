# Example: merging Goodreads and StoryGraph

`goodreads_library_export.csv` and `storygraph_export.csv` are invented exports of the same reader's library in each
tracker's layout. One book is in both (rated 4 on Goodreads and 3.75 on StoryGraph, finished a day apart); one is
only on Goodreads (to-read) and one only on StoryGraph (did not finish, with an Amazon ASIN instead of an ISBN).

    python scripts/books_convert.py examples/two_trackers/goodreads_library_export.csv examples/two_trackers/storygraph_export.csv --out examples/two_trackers/output --notes

## What it writes

The report:

```
# Library report

- goodreads_library_export.csv: goodreads, 2 books
- storygraph_export.csv: storygraph, 2 books

Books: 3 (read: 1, to-read: 1, did-not-finish: 1)

| Year | Books read | Pages | Average rating |
|---|---|---|---|
| 2026 | 1 | 312 | 4.0 |

Most-read authors: Edith Marlow (1)

Longest book read: The Quiet Harbour (312 pages)

## Notes

- 1 book was in more than one file and merged; 2 differing ratings, statuses or dates kept the first file's value (listed below).
- 2 books have no ISBN; trackers match those by title and author, and may pick another edition.
- 1 did-not-finish book keeps that shelf; StoryGraph reads it as DNF, Goodreads as a custom shelf.

## Differences between files (first file's value kept)

| Book | Field | Kept | Other file |
|---|---|---|---|
| The Quiet Harbour | rating | 4 | 3.75 |
| The Quiet Harbour | date read | 2026-02-14 | 2026-02-15 |
```

`library.csv` (Goodreads' values win for the shared book and the report lists what differed; StoryGraph adds its
tag and the owned flag; the two finish dates a day apart count as one read):

```
title,authors,isbn13,status,rating,date_read,date_added,dates_read,read_count,pages,year,shelves,owned,review
The Quiet Harbour,Edith Marlow,9780306406157,read,4,2026-02-14,2026-01-03,2026-02-14,1,312,2019,"book-club, cosy",yes,Loved the ending.
Ledgers of the Sun,Bayo Okafor,,to-read,,,2026-03-01,,0,540,2024,,,
Night Trains,Mara Quinn,,did-not-finish,,,2026-04-02,,0,,,,,
```

`notes/The Quiet Harbour.md`:

```
---
title: "The Quiet Harbour"
author:
  - "Edith Marlow"
isbn13: "9780306406157"
status: "read"
rating: 4
date_read: 2026-02-14
date_added: 2026-01-03
pages: 312
year: 2019
tags:
  - book-club
  - cosy
---

# The Quiet Harbour

by Edith Marlow

## Review

Loved the ending.
```

`goodreads-import.csv` holds the same three books in the Goodreads layout, ready for StoryGraph or another tracker.
