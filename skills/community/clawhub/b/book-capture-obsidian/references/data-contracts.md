# Data Contracts

Contents: [1) ISBN Extraction Output (`extract_isbn.py`)](#1-isbn-extraction-output-extract_isbnpy) · [2) Metadata Resolution Output (`resolve_metadata.py`)](#2-metadata-resolution-output-resolve_metadatapy) · [3) Upsert Input Contract (`upsert_obsidian_note.py`)](#3-upsert-input-contract-upsert_obsidian_notepy) · [4) Upsert Output Contract](#4-upsert-output-contract) · [5) Photo Ingest Output (`ingest_photo.py`)](#5-photo-ingest-output-ingest_photopy) · [6) Migration Output (`migrate_goodreads_csv.py`)](#6-migration-output-migrate_goodreads_csvpy) · [7) Dashboard Output (`generate_dashboard.py`)](#7-dashboard-output-generate_dashboardpy) · [Safety Rules](#safety-rules)

All scripts return deterministic JSON envelopes:

```json
{
  "stage": "string",
  "ok": true,
  "error": null
}
```

Additional fields vary per stage.

Secrets are excluded from every envelope, including provider warnings. Metadata responses are normalized before they enter these contracts.

## 1) ISBN Extraction Output (`extract_isbn.py`)

```json
{
  "stage": "extract_isbn",
  "ok": true,
  "error": null,
  "source_image": "...",
  "method": "barcode|ocr",
  "isbn13": "978...",
  "isbn_candidates": ["978..."],
  "warnings": []
}
```

## 2) Metadata Resolution Output (`resolve_metadata.py`)

```json
{
  "stage": "resolve_metadata",
  "ok": true,
  "error": null,
  "isbn13": "978...",
  "metadata": {
    "title": "...",
    "authors": ["..."],
    "publisher": "...",
    "published_date": "...",
    "description": "...",
    "page_count": 123,
    "language": "en",
    "categories": ["..."],
    "cover_image": "...",
    "source": "openlibrary|google_books",
    "source_url": "..."
  },
  "warnings": []
}
```

## 3) Upsert Input Contract (`upsert_obsidian_note.py`)

```json
{
  "isbn13": "978...",
  "tags": ["book", "science", "philosophy"],
  "metadata": {
    "title": "...",
    "authors": ["..."],
    "publisher": "...",
    "published_date": "...",
    "description": "...",
    "page_count": 123,
    "language": "en",
    "categories": ["..."],
    "cover_image": "...",
    "source": "photo|goodreads_csv|manual",
    "source_url": "..."
  }
}
```

Optional top-level keys: `shelf` (default `inbox`), `goodreads_book_id` (identity when there is no ISBN).

`--metadata-json -` reads the same object from stdin; file input and legacy Python call patterns remain supported.

Without ISBN/Goodreads ID, the writer derives and stores `capture_key` from a supported Open Library/Google Books URL, title, authors and available publisher/year. Without a supported URL, a nonempty author is required. Only other non-ISBN/non-Goodreads notes with the same key can match; multiple matches fail rather than choosing an arbitrary note. A note whose identity fields cannot be parsed is skipped with a `warnings` entry unless its raw text or filename contains a requested identifier as a whole token; then the capture fails. ISBN-10/ISBN-13 are normalized to the same identity. Explicit and automatic targets share compatibility checks: conflicting ISBN or Goodreads IDs are rejected, and an update through a matching weaker key retains known ISBN/Goodreads identity instead of downgrading it. Simple identity scalar nulls and quoted strings with trailing comments are supported without a general YAML parser. Work identity is not edition identity. Changing hints can intentionally produce a separate capture; no ISBN is invented.

`published_date` is used to derive `year` and is not stored in the note frontmatter.

## 4) Upsert Output Contract

```json
{
  "stage": "upsert_obsidian_note",
  "ok": true,
  "error": null,
  "note_path": "...",
  "created": true,
  "updated": true,
  "preserved_user_content": false,
  "isbn13": "978...",
  "title": "...",
  "shelf": "inbox",
  "tags": ["book", "science-fiction"],
  "related_links": ["[[Books/...]]"]
}
```

Notes and dashboards render/read before atomic sibling-temp publication. Updates use replacement; creates/moves use non-clobbering hard-link publication, then source cleanup. Without hard-link support, an exclusive `O_EXCL` reservation keeps the no-clobber rule before the complete file replaces it; readers may briefly see it empty. Errors can include `published` and `cleanup_pending`: after publication a retained source/duplicate is safer than rollback. A move is not a cross-path transaction; crash recovery may need duplicate cleanup. Directory sync is used on POSIX, not Windows; newly created destination ancestry is synced before move-source removal. Use a single writer and keep affected files quiescent during updates and moves: pause ordinary Obsidian edits and overlapping captures/imports. Atomic publication does not serialize edits, and a concurrent edit after the initial read may be replaced or lost when a move source is removed. Containment checks reject existing symlink escapes but do not sandbox hostile concurrent directory changes.

New notes use `<!-- BOOK_CAPTURE:USER_NOTES -->` before the user section. Existing first exact `## User Notes` boundaries and legacy auto markers remain supported. Repeated user headings are kept; ambiguous boundary-free notes are retained whole, so upgrades may keep some old generated text. External headings/marker syntax are escaped.

## 5) Photo Ingest Output (`ingest_photo.py`)

```json
{
  "stage": "ingest_photo",
  "ok": true,
  "error": null,
  "image_path": "...",
  "isbn13": "978...",
  "note_path": "...",
  "extract": {"...": "..."},
  "metadata": {"...": "..."},
  "upsert": {"...": "..."},
  "warnings": []
}
```

The ingest pipeline does not call the note upsert when ISBN extraction or metadata resolution fails. Provider fallback details remain in `warnings`.

## 6) Migration Output (`migrate_goodreads_csv.py`)

```json
{
  "stage": "migrate_goodreads_csv",
  "ok": true,
  "error": null,
  "csv_path": "...",
  "dry_run": true,
  "stats": {
    "created": 0,
    "updated": 0,
    "unchanged": 0,
    "skipped": 0,
    "moved": 0,
    "total_processed": 0
  },
  "errors": [],
  "enrichment": {
    "enabled": true,
    "stats": {
      "cache_hits": 0,
      "network_calls": {"openlibrary": 0, "google_books": 0},
      "google_skipped_cooldown": 0,
      "google_skipped_budget": 0,
      "rate_limited": {"openlibrary": 0, "google_books": 0}
    },
    "warnings": {"<warning text>": 0}
  }
}
```

Dry runs call the writer's actual read/render/path planner without publication or enrichment. Additive `preview` counts (`would_create`, `would_update`, `would_skip`, `would_move`) describe each row against the current vault, not a simulated sequential import. They exclude invalid rows, counted in `stats.skipped` with `errors`. For compatibility `stats.unchanged` still counts validated dry-run rows; it does not assert those notes exist or are unchanged. Repeated rows or colliding future paths can yield different live counts; enrichment may also change metadata. A dry run cannot prove write permissions or future filesystem availability.

`network_calls.google_books` counts HTTP attempts, including retries, against the per-run budget.

## 7) Dashboard Output (`generate_dashboard.py`)

```json
{
  "stage": "generate_dashboard",
  "ok": true,
  "error": null,
  "dashboard_path": "...",
  "updated": true,
  "counts": {
    "total_books": 0,
    "to_read_count": 0,
    "reading_count": 0,
    "finished_count": 0,
    "inbox_count": 0
  },
  "shelves": {"read": 0}
}
```

## Safety Rules

- Never include credentials, tokens, or personal identifiers in any contract.
- Keep output deterministic (stable keys and value types) to simplify automation.
