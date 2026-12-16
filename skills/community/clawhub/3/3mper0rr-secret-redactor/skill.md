---
name: secret-redactor
description: Detects and replaces credentials, tokens, and PII in logs, terminal output, HTTP dumps, and config files before they are pasted into reports, tickets, or AI chats. Use when the user wants to sanitize, scrub, or anonymize output that may contain secrets.
---

# Secret Redactor

Sanitize text before it leaves the machine. Assume every matched value is a
live credential until the user says otherwise.

## Workflow

1. Scan the input with the patterns below (case-insensitive where sensible).
2. Replace each match with `<REDACTED:type:hhhhhhhh>` where `hhhhhhhh` is the
   first 8 hex chars of SHA-256(value). Same secret -> same tag, so the text
   stays correlatable without leaking the value.
3. Output the redacted text, then a summary table: `type | count`.
4. If any real secret was found, add: "Rotate these credentials; treat them as
   exposed since they were written to disk or transmitted."

## Detection patterns

| Type | Pattern |
|------|---------|
| AWS access key ID | `\b(AKIA|ASIA)[0-9A-Z]{16}\b` |
| GitHub token | `\bgh[pousr]_[A-Za-z0-9]{30,}\b`, `github_pat_[A-Za-z0-9_]{20,}` |
| Slack token | `xox[baprs]-[A-Za-z0-9-]{10,}` |
| Google API key | `AIza[0-9A-Za-z_-]{35}` |
| Stripe key | `\b(sk|rk)_(live|test)_[0-9A-Za-z]{16,}\b` |
| LLM API key | `sk-ant-[A-Za-z0-9_-]{20,}`, `sk-[A-Za-z0-9_-]{20,}` |
| JWT | `eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}` |
| Private key block | `-----BEGIN [A-Z ]*PRIVATE KEY-----` ... matching `END` line |
| Auth header | `(Authorization:\s*)(Bearer|Basic)\s+\S+` |
| URL credentials | `://[^/\s:@]+:[^/\s@]+@` |
| Connection string | `(Password\|Pwd)\s*=\s*[^;\s]+` |
| Generic assignment | `(api[_-]?key\|secret\|token\|passwd\|password)\s*[:=]\s*['\"]?\S{8,}` |
| PII (optional, ask first) | email addresses, phone numbers, IBAN/card-like digit runs |

Also flag long high-entropy strings (>32 chars, mixed case + digits) on lines
whose key names suggest secrets, even when no pattern matches.

## Rules

- Never echo the original value back, not even partially, not even "just the
  first characters". The hash tag is the only allowed reference.
- Never write a value->tag mapping into the shared output. If a mapping is
  needed, keep it in a local file and tell the user not to share it.
- Preserve structure: line count, indentation, JSON/YAML validity, and the
  surrounding key names so the sanitized text is still readable.
- Do not redact hashes, public keys, commit SHAs, or public identifiers
  (`pk_live_...`, publishable keys) unless the user asks.
- When uncertain whether a string is sensitive, redact it and note the choice.
- Redaction is lossy by design: warn the user to keep the original locally.
