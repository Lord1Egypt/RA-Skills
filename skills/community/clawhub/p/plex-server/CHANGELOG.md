# Changelog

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
