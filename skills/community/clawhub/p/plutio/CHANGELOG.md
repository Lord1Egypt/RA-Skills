# Changelog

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
