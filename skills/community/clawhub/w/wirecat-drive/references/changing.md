# Changing documents

## Local changes

`tags add`, `notes add` and `memories extract --yes` stay in the local store; Google sees none of them.
`memories extract` sends the document's text to the owner's configured model: ask before running it on a document the
owner has not named.

## Google files

Commands that change Google files need a sign-in that allows changes (the default, not `--access read`) and the
owner's request.

A text, `.docx` or `.xlsx` file stored in Drive:

1. Read it: `files download FILE_ID --json`, `files sheets show` or `files documents show`. Keep its `sha256`.
2. Write it with `files update`, `files sheets update` or `files documents update` and
   `--expected-fingerprint <sha256 you read>`.
3. A `conflict` means it changed since you read it: read it again and redo the edit.

Never write back a text with `truncated: true` or with no `sha256`.

`--read-only`, or `WCDRIVE_READ_ONLY=1` in the environment, refuses every change with exit 5.

## MCP

Prefer the commands when you can run them. For a client that cannot (a chat app, a remote agent),
`drive personal mcp serve` serves them over MCP, `--http` for ChatGPT and Claude in the browser: `drive_tools_search`
finds a command, `drive_read` and `drive_write` run it, with the same profile and permissions as the command line.
`drive mcp serve --profiles work,personal` (or `--profiles all`) serves several profiles; each call then names one.
