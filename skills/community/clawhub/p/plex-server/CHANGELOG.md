# Changelog

## 1.2.4 (2026-11-30)

The entry point `scripts/shield-cli.js` now has the same shape as bring's `bring-cli.js`, which
ClawHub's scanner inspects in full (plex-server 1.2.3 still reported AE1, partial inspection).

- Commands are listed explicitly in a `Map` (`COMMANDS.get(command)`) instead of an object built
  with spread and called as `COMMANDS[command](...)`; adb commands are a `Set`. Same commands.
- The entry point no longer exports anything, including the test-only hook that points plex.tv
  discovery at a mock server: tests set it through `scripts/lib/plex-http.js` and import helpers
  from their modules. The CLI runs when the file is loaded, as before when started with node.
- `config.adb_port ?? 5555` written out as an explicit check. No behaviour change (65/65 tests).

## 1.2.3 (2026-11-30)

- Comment wording in `scripts/shield-cli.js` (the module list). SkillSpector still reported the
  entry point as partially inspected (AE1); its shell-word scan reads JS comments as shell text
  and tracks quotes linearly, and the lone apostrophe in "the entry point's error messages" left
  a quote open to the end of the file. No code change.

## 1.2.2 (2026-11-30)

In response to the HIGH findings (AE1, partial inspection) of the ClawHub SkillSpector scan of 1.2.1.

- The entry point's error messages moved to `scripts/lib/messages.js` (pure functions that only
  build text), so `scripts/shield-cli.js` contains no template strings next to its command
  dispatch, which the scanner could not prove were not command strings. Same wording (tested).
- SKILL.md names only the file the agent runs (`scripts/shield-cli.js`) and says the other modules
  are in `scripts/` and `scripts/lib/`, instead of naming each one.

## 1.2.1 (2026-11-30)

In response to the HIGH SkillSpector findings of 1.2.0 ("referenced artifact was not completely
inspected" for `scripts/shield-cli.js`).

- The CLI is split into small modules under `scripts/lib/` (config storage, plex.tv/server HTTP
  client, adb helpers, argument parsing, one file per command group), so every file can be
  inspected in full. `scripts/shield-cli.js` stays the entry point; every script is below 10 KB.
- No behaviour change: same commands, flags, output, exit codes, environment variables and
  config file.
- `scripts/secret-input.js`: comments reworded (the hidden prompt does not show typed
  characters); no code change.
- Tests: every `.js` file under `scripts/` is below 10 KB, and requiring a module writes no files
  and starts no processes.

## 1.2.0 (2026-11-29)

In response to the ClawHub security audit of 1.1.0.

- **Setup picks the right server's address.** `setup --server N` used to take the N-th local
  connection in plex.tv's whole device list, which could belong to another device (a player, a
  friend's shared server) and send the token there. Servers and their connections are now parsed
  per device (`scripts/plex-resources.js`), shared with `discover`.
- **HTTPS by default.** Discovery asks plex.tv for HTTPS and relay connections (`includeHttps=1`,
  `includeRelay=1`), which it otherwise leaves out. Setup stores the server's HTTPS (`*.plex.direct`) connection and no longer
  builds a plain `http://` URL. A server without HTTPS stops setup with an explanation;
  `--allow-http` accepts plain HTTP explicitly and prints a warning. `configure` with an `http://`
  URL (or none) still works and warns.
- **No ADB target unless asked.** Setup no longer copies the Plex server's address into
  `shield_ip`; ADB is configured only with `--shield-ip`, and re-running setup without it clears a
  target an older setup stored. Config files are unchanged until setup is run again.
- `health` without `shield_ip` no longer runs `adb connect null:5555` (and, if that answered,
  shell diagnostics): it is Plex-only until a Shield is configured.
- Docs: `setup`/`configure` store the token they used whatever its source; `PLEX_TOKEN` overrides
  it at runtime without updating the file.
- README and SKILL.md warn that network debugging grants full shell access to the Shield and that
  "Always allow" persists until revoked, and explain how to revoke it. SKILL.md has a "What the
  skill accesses" section and asks the agent to confirm before `reboot` / `restart-plex`.
- `format` takes `--lang it|en` (or `PLEX_FORMAT_LANG`). Italian stays the default; the Italian
  plural ("risultatoi trovatoi") is fixed. The formatter lives in `scripts/plex-format.js`.
- SKILL.md declares the capabilities the CLI uses (`permissions: env, network, shell, file_read,
  file_write`).
- Tests: per-device parsing and connection choice, HTTPS/`--allow-http`, no implicit ADB target,
  `format` languages.

## 1.1.0 (2026-11-29)

Security: the Plex token no longer goes on the command line, into URLs or into chat.

- **Breaking:** `discover`, `setup` and `configure` no longer take the token as an argument. The token
  comes from the `PLEX_TOKEN` environment variable, a hidden prompt in a terminal, or stdin with
  `--token-stdin`. Without any of these, the command exits with code 2 instead of waiting for input.
- **Breaking:** the other setup arguments are flags now: `setup [--server N] [--shield-ip IP]`,
  `configure --shield-ip IP [--plex-url URL]`. Old positional calls are refused with a message that
  never repeats the arguments.
- Plex API and plex.tv requests use Node's built-in `fetch` with the token in the `X-Plex-Token`
  header. `curl` is no longer used, so the token no longer appears in process listings or URLs.
- `PLEX_TOKEN`, when set, takes precedence over the token stored in `config.json`. Existing config
  files keep working unchanged.
- `adb` child processes no longer inherit `PLEX_TOKEN`.
- SKILL.md: the agent must never ask for the token in chat; `PLEX_TOKEN` is declared as a secret in
  `metadata.openclaw.config`, and Node is declared under `requires.bins`.
- README and SKILL.md examples updated for bash and PowerShell 7; offline tests added
  (`node --test tests/`).
- HTTP redirects are refused, so the `X-Plex-Token` header is never forwarded to another address.
- Every request URL is built by one guard: the endpoint must be an absolute path and the result
  must stay on the configured server's origin with no user info. Values taken from server
  responses (search `ratingKey`) must be numeric before they go into a request path.
- The token itself is shape-checked (8-512 URL-safe characters: letters, digits, `.`, `_`, `~`,
  `-`, which covers classic and JWT-style Plex tokens) at setup and at runtime; anything else is
  refused before it is stored or sent. Such a token looks the same raw, URL-encoded or escaped,
  so redaction always finds it; error text is redacted too, and so are `token` fields.
- `--plex-url` must also parse as a URL (malformed IPv6 literals are refused).
- Any argument that contains the token (a search query, `--shield-ip`, ...) is refused before
  anything is stored or sent, and everything the CLI prints passes a final redaction step, so a
  token that only appears after a response is parsed (JSON `\u` escapes) is never printed.
- Server responses are redacted before they are parsed or printed: the token that was sent,
  `X-Plex-Token=` values (Plex puts them in update download links) and `accessToken` fields
  become `***`, so commands like `updater-status` or a "could not parse" error never print a token.
- Tests: the `child_process` spy no longer writes the child environment to disk (it records only
  whether test sentinels appear), and temporary test homes are removed after each test.
- `--server`, `--shield-ip` and `--plex-url` refuse a missing value or one starting with `-`, without
  repeating it.
- A blank or whitespace-only token (environment, stdin or prompt) counts as missing. On normal
  commands, a blank `PLEX_TOKEN` counts as unset and the stored token is used; a blank stored
  token (from an older config) counts as missing too.
- `--token-stdin` is accepted only as the exact argument; `--token-stdin=...` is refused (exit 2)
  without repeating the value.
- Hidden prompt: arrow keys are ignored even when a key sequence arrives in pieces, and bracketed
  paste keeps the pasted text and drops the markers. Backspace removes a whole character, also
  for characters outside the Basic Multilingual Plane.
- `--token-stdin` reads only the first line and does not wait for EOF, and it refuses a terminal
  as stdin (that would echo the token); run without it for the hidden prompt.
- `adb` child processes drop `PLEX_TOKEN` in any letter case (Windows names are case-insensitive).
- Error messages are fixed text: they never repeat values, unknown option names or commands that
  were typed.
- `--plex-url` (and `plex_url` loaded from `config.json`, or the address returned by plex.tv during
  `setup`) must be `http(s)://host[:port]` with no user info, path, query or fragment, so a URL
  carrying `X-Plex-Token` is refused before anything is stored or sent. `--shield-ip` must be an
  IPv4 address or hostname, `--server` a non-negative integer, `scan` takes a numeric section id,
  and `search` takes 1-200 characters of plain text.

## 1.0.1

- Version published on ClawHub and covered by the security audit.
