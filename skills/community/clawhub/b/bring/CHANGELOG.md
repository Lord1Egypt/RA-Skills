# Changelog

## 1.2.4 (2026-11-30)

In response to the HIGH findings (AE1, partial inspection) of the ClawHub SkillSpector scan of 1.2.3.

- The entry point's three error messages moved to `scripts/lib/messages.js` (pure functions that
  only build text), so `scripts/bring-cli.js` contains no template strings next to its command
  dispatch, which the scanner could not prove were not command strings. Same wording (tested).
- SKILL.md names only the file the agent runs (`scripts/bring-cli.js`) and says the helper modules
  are in `scripts/lib/`, instead of listing every module.

## 1.2.3 (2026-11-30)

In response to the HIGH SkillSpector findings of 1.2.2.

- The CLI is split into small modules under `scripts/lib/` (local files, input checks, email and
  password sources, the Bring library wrapper, the command handlers, the usage text), so every
  file can be inspected in full. `scripts/bring-cli.js` stays the entry point. No behaviour change:
  same commands, arguments, output, exit codes, environment variables and local files.
- `scripts/secret-input.js`: the header comment is reworded; no code change.
- Tests: every file under `scripts/` must stay below 10 KB, and requiring a `scripts/lib/` module
  must have no side effects.

## 1.2.2 (2026-11-29)

In response to the ClawHub security audit of 1.2.1.

- `config.json` (which can hold the Bring password) and `token.json` (session tokens) are now
  readable by the owner only: the folder is created with mode 0700 and the files with 0600. An
  existing file with looser permissions, from an older version, is tightened before it is read or
  rewritten. On Windows these modes don't apply; SKILL.md says so.
- Tests: the modes are checked through a preloaded fs spy, so the test also runs on Windows.

## 1.2.1 (2026-11-29)

In response to the ClawHub security audit of 1.2.0.

- Fix: `findlist` crashed on a real account. bring-shopping 2.x returns `{ lists: [...] }` from
  `loadLists()` and the CLI called `.filter()` on that object; the test stub had hidden it by
  returning a bare array (the stub now matches the library).
- `lists` and `findlist` print only each list's UUID, name and theme, so nothing else the API adds
  to a list (such as members) reaches the agent. `lists` keeps its `{ "lists": [...] }` shape.
- The skill never reads list members or pending invitations. `references/api.md` used to document
  those library methods although the CLI never calls them; it now documents only the calls the
  CLI makes (with the real `loadLists()` shape), and SKILL.md has a "What the skill accesses"
  section. The description says the same.
- SKILL.md declares the capabilities the CLI uses (`permissions: env, network, file_read, file_write`).
- Errors from the Bring library (login, failed requests) are printed as fixed text naming only the
  CLI command. The library's own messages can contain the item name, note and list UUID.
- Local file problems (permissions, disk space) get their own fixed message instead of being
  reported as login or network failures. If only the session cache cannot be written, the command
  still runs with a warning.
- The description now names the catalog and translation lookups and the local credential and
  session storage, and says the CLI never calls the list-member or invitation APIs.
- `references/api.md` lists the fields `details` prints (it includes `assignedTo` and `imageUrl`);
  notes come from `items` (`specification`).
- Tests: list output, the never-called APIs and fixed-text library errors are covered; temporary
  test homes are removed.

## 1.2.0 (2026-11-29)

Security: the Bring password no longer goes on the command line or into chat.

- **Breaking:** `configure` no longer takes the password as an argument. Usage is now
  `configure [email] [--password-stdin]`. The password comes from the `BRING_PASSWORD` environment
  variable, a hidden prompt in a terminal, or stdin with `--password-stdin`. Without any of these the
  command exits with code 2 instead of waiting. The old `configure <email> <password>` form is
  refused with a message that never repeats its arguments.
- A password supplied through `BRING_PASSWORD` is used for login but not written to `config.json`
  (`password` is stored as `null`). Passwords from the prompt or stdin are stored as before.
- `BRING_EMAIL` / `BRING_PASSWORD`, when set, take precedence over the stored values. Existing config
  files keep working unchanged.
- SKILL.md: the agent must never ask for the password in chat; `BRING_EMAIL` and `BRING_PASSWORD`
  (as a secret) are declared in `metadata.openclaw.config`, with `node` and `npm` under
  `requires.bins`. Documents what is stored locally.
- Offline tests with a stub `bring-shopping` module (`node --test tests/`).
- A blank or whitespace-only password (environment, stdin or prompt) counts as missing. Leading and
  trailing spaces in a real password are kept.
- Hidden prompt: arrow keys are ignored even when a key sequence arrives in pieces, and bracketed
  paste keeps the pasted text and drops the markers. Backspace removes a whole character, also
  for characters outside the Basic Multilingual Plane (such as emoji).
- `--password-stdin` reads only the first line and does not wait for EOF, and it refuses a
  terminal as stdin (that would echo the password); run without it for the hidden prompt.
- `token.json` now records the account email (lowercased; nothing derived from the password). A
  cached session is only reused for the same account: if `BRING_EMAIL` or the stored email differs,
  or an older cache has no email, the CLI logs in again and overwrites the cache. After changing the
  Bring password, run `renew`.
- `--password-stdin` is accepted only as the exact argument; `--password-stdin=...` is refused
  (exit 2) without repeating the value.
- On normal commands, a blank or whitespace-only `BRING_EMAIL` or `BRING_PASSWORD` counts as unset
  and the stored values are used.
- Error messages are fixed text: they never repeat values, unknown option names, list names,
  search terms or commands that were typed.
- `configure`: a blank `BRING_EMAIL` counts as unset, and the email must be a valid address before
  anything is saved. The config is only written after the test login succeeds, so a failed
  login never replaces working stored credentials.
- List commands check their values before logging in: list UUIDs must be UUIDs (also a stored
  `defaultListUuid`), locales must look like `de-DE`, and item names and notes must be 1-100
  characters without `&`, `=`, `%` or `+`, because `bring-shopping` sends them unencoded.

## 1.1.1

- Version published on ClawHub and covered by the security audit.
