# The local copy, meeting notes and mirrors

What the syncs keep on this computer. wcat searches the same copy; read here when wcat is not installed or the task
is about the copy itself. Every command starts with the owner's profile: `notion <profile> …`.

## Sync

- `folders add <page>` chooses a page or database; the next `sync` copies it and everything under it.
- `sync --json` copies what changed. `meta.issues` and `item.warnings` name pages Notion would not give; the answer
  then says `meta.complete: false`, though the rest was synced. A sync that stopped before the end of its pass also
  says `meta.complete: false`, with a `next` step: run `sync` again, as it says. `item.pending` above 0 means the
  same. `status --json` says how far it is.
- A `timeout` error with reason `notion.timeout-too-short` means the run had no time to keep anything: run it again
  with a longer `--timeout`.

## Search and read the copy

- `search '<words>' --json` searches the copy, Lucene syntax; each hit's `id` is the page id. Then
  `documents show <id> --json` gives its text, `documents context <id>` its tags, notes, memories and people.
- An answer with `missing` on `synced_at` means the copy is over a day old: run `sync --json` first.
- `documents history <page> --json` lists the versions the syncs kept; `--revision <n>` shows one.
- `changes --since 1d --json` lists what the syncs added, changed, deleted or found no longer visible. A page
  `unavailable` there was not deleted: Notion stopped showing it to the token.

## Meeting notes

- `meetings sync --json` copies Notion AI meeting notes into the shared meetings; then `meetings list --json`,
  `meetings transcript <id> --json` and `meetings summary <id> --json` read them offline.
- A refusal with reason `notion.meeting-notes-unavailable` means the workspace has none for this user: tell the
  owner.

## Mirrors

A mirror pairs a local folder of Markdown files with the pages under one Notion page.

- `mirrors preview --json` shows the plan; `mirrors sync --json` runs it.
- A stop with reason `mirror.too-many-deletions` or `mirror.too-many-replacements` is for the owner to approve: tell
  them, never pass `--allow-deletions`, `--allow-replacements` or `--replace` yourself.
- `meta.issues` with reason `mirror.partial` means some files were not synced: `mirrors conflicts list --json` and
  `mirrors conflicts show <id> <path> --json` show why. Settle a conflict with
  `mirrors conflicts resolve <id> <path> --keep local|notion|both` only when the owner said which side.
