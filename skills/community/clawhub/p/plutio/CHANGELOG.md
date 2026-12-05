# Changelog

## 3.0.1 (2026-11-30)

In response to the HIGH findings of the ClawHub SkillSpector scan of 3.0.0.

- When the Plutio API rejects a cached token before it expires (401), the CLI now gets a new token
  and retries the request once; a rejected new token is reported as before. The setup guide no
  longer tells users to delete `~/.config/plutio/token.json` by hand.
- SKILL.md declares how the skill runs: the agent starts the CLI with `python3` through `exec`, so
  `allowed-tools: ["exec"]` and the `shell` permission are listed.
- The docs call the cached credential an "OAuth token" (what the CLI gets from Plutio's OAuth
  client-credentials endpoint). What is stored, where, and for how long is unchanged and still
  described in SKILL.md.

## 3.0.0 (2026-11-29)

In response to the ClawHub security audit of 2.2.0: task changes could still go through when the
confirmation options were left out.

- **Breaking:** `create-task` and `update-task` now require `--dry-run` or `--confirm CODE`. A change
  without either is refused with exit code 2 before any credential is read or request is sent.

### Migration from 2.x

Scripts that call `create-task` or `update-task` directly must add the approval step:

```bash
# 1. preview: prints the change and a "confirm" code, sends nothing
python3 plutio-cli.py update-task --task-id ID --status closed --dry-run
# 2. after the change has been approved, send exactly that change
python3 plutio-cli.py update-task --task-id ID --status closed --confirm CODE
```

The code is tied to the workspace, task and every field, so it must come from a dry run of the
same command. Read commands (`list-projects`, `list-tasks`, `list-people`) are unchanged, and so are
the environment variables (`PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY`, `PLUTIO_SECRET`).

## 2.2.0 (2026-11-29)

In response to the ClawHub security audit of 2.1.0 (task changes could bypass the documented
confirmation step).

- `create-task` and `update-task` take `--dry-run`: it prints the exact change (method, task path,
  fields) and a confirmation code, sends nothing and reads no credentials.
- `--confirm CODE` sends the change only if it is exactly the one the dry run showed; any
  difference (another task, field or value) is refused before anything is read or sent. The
  request, the preview and the code are built by the same function, so the preview is what is sent.
- SKILL.md turns "ask first" into a procedure: dry run, show the change, then `--confirm` after the
  user's OK; for several tasks, one OK for the whole previewed list. All examples follow it.
- `--confirm` was optional for the CLI in this release (required since 3.0.0).
- Tests: dry run without credentials or requests, matching and mismatching codes, code shape, and
  a docs check that every documented change uses `--dry-run` or `--confirm`.

## 2.1.0 (2026-11-29)

In response to the ClawHub security audit of 2.0.0.

- `--subdomain`, `--json` and `--credentials-stdin` are accepted after the command as well as
  before it. Most documented examples put them after the command, where the CLI rejected them
  with "Invalid arguments". A value given before the command is kept unless repeated after it.
- The token cache `~/.config/plutio/token.json` is created with mode 0600 instead of being
  created first and restricted afterwards. An existing cache that others can read (left by an
  older version) is tightened to 0600 before it is read or rewritten; if that fails, the token is
  used for that run only and not cached. The config folder is created with mode 0700.
- Docs describe what the skill really does:
  - SKILL.md gets a "What the skill accesses" section (Plutio API only, the environment variables, the
    token file) and says that `list-people` returns members' names, emails and IDs;
  - creating or changing tasks needs the user's go-ahead, with one confirmation for a list of tasks;
  - the description no longer promises "full field support" for task creation.
- Examples rewritten with options the CLI accepts. The Matrix notification example (which sent task
  titles to a hard-coded recipient), the Task Scheduler job and the personal subdomain and paths are
  gone. No workflow sends data anywhere except the Plutio API.
- `references/api-endpoints.md`: base URL corrected to v1.11 (it said v1.8); the delete and
  get-person endpoints, which the CLI never calls, are no longer documented.
- SKILL.md declares the capabilities the CLI uses (`permissions: env, network, file_read, file_write`).
- Tests: every CLI call in the docs is checked against the real parser; options after the command;
  token file mode.

## 2.0.0 (2026-11-29)

Security: Plutio credentials no longer go on the command line or into chat.

- **Breaking:** `--app-key` and `--secret` are removed. Credentials come from the `PLUTIO_APP_KEY`
  and `PLUTIO_SECRET` environment variables (the docs already said so, but the code never read
  them), from stdin with `--credentials-stdin` (two lines: app key, then secret), or from a hidden
  prompt in a terminal. Without any of these the CLI exits with code 2 instead of waiting. The old
  flags are refused with a message that never repeats their values. To migrate, delete
  `--app-key …` and `--secret …` from your commands and set the environment variables.
- `--subdomain` is optional when `PLUTIO_SUBDOMAIN` is set.
- argparse error messages no longer echo unrecognized arguments or invalid values.
- `--credentials-stdin` is accepted only as the exact argument; `--credentials-stdin=...` (or any
  flag given a value it doesn't take) is refused with exit code 2 without repeating the value.
- On Windows, a NUL stdin is no longer mistaken for a terminal, so the CLI cannot hang on a prompt.
- HTTP uses `urllib.request` instead of the third-party `requests` package, so the CLI really is
  standard library only, as the README said. Requests now have a 30-second timeout. Redirects are
  refused, so neither the credentials nor the bearer token can be forwarded to another host.
- `--credentials-stdin` reads exactly two lines and does not wait for EOF, and it refuses a
  terminal as stdin (that would echo the credentials); run without it for the hidden prompt.
- The hidden prompt never falls back to reading with echo: if the terminal cannot hide input, the
  CLI stops without reading and points to the environment variables or `--credentials-stdin`.
- SKILL.md: the agent must never ask for credentials in chat; `PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY`
  and `PLUTIO_SECRET` (the last two as secrets) are declared in `metadata.openclaw.config`, with
  `python3` under `requires.bins`.
- Docs: removed the chat-based setup, every example with credential flags, the aliases that passed
  secrets, the commands that printed secrets, and the `cmdkey /pass:` example. Session examples use
  `read -rs` (bash) and `Read-Host -MaskInput` (PowerShell 7); shell profiles are no longer
  recommended for secrets.
- Offline tests against a local mock API (`python -m unittest discover -s tests`).
- Parser errors are replaced with a fixed message ("Invalid arguments. Run with --help."), naming
  an option only when the parser defines it; rejected credential options are not named either.
- Values are checked before any request: subdomain, IDs (`--project-id`, `--task-id`,
  `--board-id`, `--group-id`, `--assignee-id`, `--label-ids`), `--skip`/`--limit` ranges,
  `--status`/`--priority`, `--due-date` (YYYY-MM-DD), `--title`, `--description` and
  `--custom-fields` (a JSON object). Rejections exit 2 and name only the option.

## 1.0.1

- Version published on ClawHub and covered by the security audit.
