# Example: three books, one messy clippings file

`My Clippings.txt` is invented. It has the problems real files have: a highlight saved twice, a highlight that was
extended (so the Kindle kept both versions), a note on a highlight, a bookmark, a book whose title has brackets in
it, a book past the publisher's clipping limit, and a German entry.

    python scripts/kindle_export.py "examples/three_books/My Clippings.txt" --out examples/three_books/output

`output/` is what it writes (the JSON file is left out here). Read `output/export-report.md` first: it lists the
two duplicates removed, the note attached, the bookmark left out, and the book that hit the clipping limit.
