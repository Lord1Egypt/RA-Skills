# Troubleshooting

## No ISBN extracted from a photo

`extract_isbn.py` returns `ok=false` with `no valid ISBN found`.

- Check the barcode is sharp and fills a good part of the frame; a photo of the back cover works best.
- Run `PY {baseDir}/scripts/extract_isbn.py --diagnose-deps` to see which of `zbarimg`, `pyzbar`, `pytesseract` and `tesseract` are available. Install `zbar-tools` (Debian/Ubuntu) or `zbar` (Homebrew) for barcodes, `tesseract-ocr` for OCR.
- If OCR times out, raise `BOOK_CAPTURE_TESSERACT_TIMEOUT_SECONDS`.
- Otherwise ask the user for the ISBN or title and use `resolve_metadata.py`.

## Metadata not found, or notes without a description

- `warnings` lists each provider's answer. `openlibrary returned no entry` and `google books returned no items` are real misses; try a title lookup.
- `cooling down` or `per-run request budget reached`: the guard paused Google. Keep the cache; resume after the reported wait and actual quota reset. Only selected providers may fill gaps; Google-only can leave metadata missing.
- `google books quota limit (403)`: check the project's Books quota. Ordinary 400/403 can instead mean a bad request, disabled API or incompatible key restriction; inspect the Cloud console without logging the key. See [API requirements](configuration.md#metadata-providers-and-api-requirements).
- `found no close title/author match`: candidates did not match; request an ISBN rather than choosing another book.
- For stale/wrong cached metadata, verify the source then clear the cache only if needed. This also removes cooldown state: wait out any active quota pause first.

## A note did not update

- Check `created`, `updated` and `note_path` in the JSON.
- Notes are matched by `isbn_13`/`isbn_10`, then `goodreads_book_id`, then `capture_key` for captures without either. A note created by hand without these fields is not matched; add `isbn_13` to its frontmatter.
- Generated content is regenerated on each run; personal notes after `<!-- BOOK_CAPTURE:USER_NOTES -->` (or an older first `## User Notes` heading) are kept.

## A capture failed with an identity or ambiguity error

- `conflicting ISBN identity`, `incompatible identity` or `ambiguous identity` names the note involved. Fix its `isbn_13`/`isbn_10`/`goodreads_book_id`, or pass `--target-note` for the intended note. The writer never guesses between notes.
- A note whose identity fields cannot be read (mismatched ISBNs, broken quotes) is skipped with a warning when it does not mention the requested book; fix it when convenient.

## Notes are not created on a USB drive or network folder

- Filesystems without hard links (FAT/exFAT, some network or FUSE mounts) use an exclusive reservation instead; Obsidian may briefly see an empty note while it is published. Other publication errors are reported with `published` and `cleanup_pending`.

## The dashboard shows zero books

- `--notes-dir` (or `BOOK_CAPTURE_NOTES_DIR`) must point at the folder that holds the notes.
- Status counts come from the `shelf` property. Custom shelf names can be mapped with `BOOK_CAPTURE_SHELVES_TO_READ`, `BOOK_CAPTURE_SHELVES_READING` and `BOOK_CAPTURE_SHELVES_READ`.
- The tables need the Dataview community plugin in Obsidian.

## The Goodreads import skips rows

`errors` names the line and reason. A row without a title is always skipped. Encoding errors usually mean the file was re-saved in another program; export again from Goodreads.
