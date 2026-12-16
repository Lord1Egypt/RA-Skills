# Security Policy

## Credential & Token Handling

- **Host-locked authentication:** Parent credentials (`PROCARE_EMAIL` / `PROCARE_PASSWORD`) are sent **only** over HTTPS to `https://online-auth.procareconnect.com/sessions`.
- **Host-locked tenant API & CDN:** Tenant `base_url` values returned by ProCare auth and media download URLs are strictly validated to `https://*.procareconnect.com` (no HTTP, no userinfo, no non-443 ports, no external hosts).
- **Non-roaming token cache:** Session tokens are cached in your OS user-cache directory (`os.UserCacheDir()/procare-cli/token.json`) with owner-only permissions (`0600` in a `0700` directory) and an ownership marker (`"owner": "procare-cli"`). `procare-cli` never reads a `.token.json` planted in the working directory and refuses to overwrite symlinks or files owned by other tools.
- **Safe `.env` loading:** `.env` files are parsed literally into a map (no `$VAR` expansion, no `os.Setenv`) with an explicit allowlist (`PROCARE_EMAIL`, `PROCARE_PASSWORD`, `PROCARE_DEFAULT_KID`). Foreign keys never touch `os.Environ`.

## Gated Outbound Messaging (`allow_send`)

- `messages send` is **disabled by default** (`allow_send: false`) and exits with code `78` before any network call.
- Enabling outbound messaging requires an explicit trusted source: exported `PROCARE_ALLOW_SEND=true`, `--config <path>`, exported `PROCARE_CONFIG`, or `<user-config-dir>/procare-cli/config.json`.
- Implicit working-directory `config.json` and `.env` files **cannot** enable `allow_send` or redirect `token_cache_path`.
- `messages send --dry-run` works even when `allow_send` is `false` so agents can safely preview payloads without network side effects.
- **No automatic write retries:** Outbound `messages send` requests are attempted once and are never automatically retried on `5xx` or transport errors, preventing duplicate message delivery (automatic `429`/`5xx` retries apply only to idempotent reads and login; `401` still re-authenticates since the server rejected the request).

## Media Download Hygiene

- Signed CDN downloads never include or forward `Authorization` headers (even across redirects).
- Output filenames are sanitized and strictly contained inside `--out` to prevent path traversal.
- Files are streamed to a `.part` temporary file while computing SHA-256 and atomically renamed upon completion.

## Secrets Hygiene

- Never commit `.env`, `config.json`, or `token.json` (all gitignored).
- Passwords, Bearer tokens, and `Authorization` headers are never printed to `stdout`, `stderr`, or `--dry-run` output.

## Reporting a Vulnerability

Please report security issues via GitHub Security Advisories on `github.com/stozo04/procare-cli`.
