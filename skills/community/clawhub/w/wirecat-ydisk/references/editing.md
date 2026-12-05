# Editing a file in place

Read first, then write back at the `sha256` you read, as `--expected-fingerprint`. Each edit asks as `files.delete`
does.

- A text file (`.md`, `.txt`, `.csv`): `files download <path> --json` gives the whole text and its `sha256`; write the
  new whole text with `files update <path> --expected-fingerprint <sha256>` and the text on stdin or in `--text`. A
  download with `truncated: true` or `sha256: null` cannot be written back.
- An `.xlsx`: `files sheets show <path> [range] --json`, then `files sheets update <path> <range> --values <json rows>
  --expected-fingerprint <sha256>`. A formula cell is refused unless `--replace`: ask the owner first.
- A `.docx`: `files documents show <path> --json`, then `files documents update <path> --payload <json edits>
  --expected-fingerprint <sha256>`, by the paragraph indexes `show` gave.
- A new `.xlsx` or `.docx`: `files sheets create <path> --values <json rows>` or `files documents create <path>
  --payload <json paragraphs>`. Either refuses a path that is already there (`office.file-exists`).

A `conflict` (`mirror.remote-changed`) means the file changed since you read it: read it again and redo the edit,
never retry with the old hash.

`files history <path>` lists what edits replaced; `files restore <path> <version> --expected-fingerprint <sha256 now>`
puts one back.
