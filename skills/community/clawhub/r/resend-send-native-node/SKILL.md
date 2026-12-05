---
name: resend-send-native-node
description: "Preview or send approved email via Resend with native Node; dry-run by default, live sends require --send, allowlisted recipients, and API key."
version: 1.0.28
risk_class: external-email-send-dry-run-default-send-gated
---

# Resend Send Native Node

Send email via the Resend.com HTTPS API.

Native Node.js. Zero dependencies. One POST call for real sends. Small enough to audit directly.

## When to use

Trigger phrases: "email me", "send an email", "mail this to", "send a notification", "email the report".

**Use this when:**
- The user wants to send an email fast, without Gmail OAuth or App Password pain
- Simple "fire and forget" sends (no inbox reading needed)
- The user has a Resend.com account (check Resend's current pricing/limits before relying on a specific quota)
- Weekly/report-style outbound messages where the body is generated from explicitly reviewed text

**Do NOT use this when:**
- The user wants to READ email (this is send-only)
- The user needs to send from a specific personal Gmail address (use a Gmail-specific skill)
- Sensitive business emails where provenance matters (Resend's default `onboarding@resend.dev` sender looks transactional)
- The recipient, sender, or final body has not been explicitly reviewed/approved for a real send

## Safety policy for agents

This skill is send-only, but it is still externally mutating. For agent use:

1. **Draft first.** Generate or inspect the exact body text before sending.
2. **Dry-run first.** The script dry-runs by default; review the printed payload.
3. **Explicit approval.** Use `--send` only after the user explicitly approves the exact `to`, `cc`, `bcc`, `from`, `reply-to`, `subject`, and body. Treat `reply-to` as response-routing control and review display-name text in `from` for spoof-like wording before any real send.
4. **Use an allowlist.** Real sends fail closed unless `RESEND_ALLOWED_TO=addr@example.com,other@example.com` is set in the process environment for approved recipients. Treat `RESEND_ALLOWED_TO` as an operator-controlled, approval-scoped guard; only the operator may provision or widen it in a separate, explicitly approved action for the exact recipients. Agents must stop on an allowlist refusal, not change the setting to get past it.
5. **No raw memory dumps.** Email only curated report text, not unfiltered memory, transcripts, logs, or private workspace context.

## How to run

The script is in `scripts/send.mjs`. Requires Node.js 18+ because real sends use native `fetch` and `AbortController`. The offline regression runner additionally uses [`--import`](https://nodejs.org/api/cli.html#--importmodule), available in Node.js 18.18.0+ on the 18.x line and 19.0.0+ on later lines.

For operator workflows, prefer `--json` so dry-runs and real sends produce a stable machine-readable receipt with `mode`, `sent`, recipients, subject, body byte count, full body SHA-256, SHA-256 prefix, allowlist status, and `resendId` on successful real sends. A successful dry-run exit only confirms that the preview ran; it does not establish real-send eligibility. Inspect `allowlist.configured` and `allowlist.blocked` in the JSON receipt before seeking separate send approval.

### Agent-safe invocation boundary

For agent-generated, user-supplied, multiline, or otherwise arbitrary `subject`, `body`, `from`, `reply-to`, `to`, `cc`, or `bcc` values, **do not interpolate those values into a shell command string**. Shell quoting is outside this script's control and can be broken before the script's dry-run, allowlist, or approval gates execute.

Canonical agent path: invoke Node directly with an argv array and pass reviewed message fields as one JSON object on stdin with `--input-json-stdin`. Keep mode flags such as `--dry-run`, `--send`, and `--json` in argv; the stdin JSON payload accepts only message fields and cannot set send mode.

Example argv shape for agents/orchestrators:

```text
argv: ["<skill-dir>/scripts/send.mjs", "--json", "--dry-run", "--input-json-stdin"]
stdin JSON: {"to":["you@example.com"],"subject":"Reviewed subject","body":"Approved body text"}
```

The shell examples below are for simple literal operator commands only. They are not the safe transfer path for arbitrary generated content.

**Basic:**
```powershell
node "<skill-dir>/scripts/send.mjs" --to "you@example.com" --subject "Hello" --body "Hi there"
```

Without `--send`, this prints a dry-run payload and does **not** send. Dry-run output includes the full reviewed body JSON plus body byte length and SHA-256 prefix; redact dry-run logs before sharing externally.

**With from address override:**
```powershell
node "<skill-dir>/scripts/send.mjs" --from "Example Sender <onboarding@resend.dev>" --to "you@example.com" --subject "Hello" --body "Hi"
```

**HTML body:**
```powershell
node "<skill-dir>/scripts/send.mjs" --html --to "you@example.com" --subject "Styled" --body "<h1>Hi</h1><p>Hello</p>"
```

**Dry run (no send, just print the payload):**
```powershell
node "<skill-dir>/scripts/send.mjs" --dry-run --to "you@example.com" --subject "Test" --body "..."
```

If `--dry-run` and `--send` are both present, dry-run wins and no email is sent.

**Real send (only after explicit approval):**
```powershell
node "<skill-dir>/scripts/send.mjs" --send --to "you@example.com" --subject "Weekly report" --body "Approved report text"
```

### All flags

| Flag | Required? | Purpose |
|---|---|---|
| `--to` | yes unless supplied by `--input-json-stdin` | Comma-separated recipient addresses |
| `--subject` | yes unless supplied by `--input-json-stdin` | Message subject |
| `--body` | yes unless supplied by `--input-json-stdin` | Inline message body; use stdin JSON instead for agent-generated or arbitrary text |
| `--cc` | no | Comma-separated cc |
| `--bcc` | no | Comma-separated bcc |
| `--from` | no | Override sender, e.g. `"Example Sender <onboarding@resend.dev>"` |
| `--reply-to` | no | Reply-to address |
| `--html` | no | Body is HTML instead of plain text |
| `--dry-run` | no | Don't send; print the JSON payload |
| `--send` | no | Actually send. Without this, the script dry-runs by default |
| `--json` | no | Print a stable JSON receipt for dry-run or real send |
| `--input-json-stdin` | no | Read message fields from one JSON object on stdin; preferred for agent-generated/arbitrary text because it avoids shell interpolation |
| `-h`, `--help` | no | Show help |

Recipients in `--to`, `--cc`, `--bcc`, and `--reply-to` must be bare email addresses. Only `--from` accepts display-name format such as `"Reports <reports@example.com>"`.

`--body-file` is intentionally not supported in the public package. Review file contents yourself and pass approved text with `--body`, or for agent workflows pass the exact reviewed message fields through `--input-json-stdin` without shell interpolation.

## Credentials

Requires process environment values:

- `RESEND_API_KEY` - starts with `re_...`
- `RESEND_ALLOWED_TO` - comma-separated recipient allowlist for real sends
- Real sends require `RESEND_ALLOWED_TO`; without it the script refuses `--send`
- Treat `RESEND_ALLOWED_TO` as operator-controlled. Only the operator may set or widen it, in a separate action explicitly approved for the exact recipients; an agent must not change it to satisfy `--send`.

**How to get one:**
1. Sign up at https://resend.com and check the current pricing/limits for the account
2. Go to **API Keys** in the dashboard
3. Click **Create API Key**, name it, and choose the least-privilege sending permission available for your account
4. Copy the key

Export it in the runtime process environment:
```powershell
$env:RESEND_API_KEY="<your-resend-key>"
$env:RESEND_ALLOWED_TO="you@example.com,reports@example.com"
```

## Sender identity

By default, emails are sent from `onboarding@resend.dev` - Resend's default sender. This may support quick testing subject to current Resend account restrictions; use a verified domain/sender for production-style mail.

**For a custom domain (later, optional):**
1. Add your domain to Resend at https://resend.com/domains
2. Configure DNS records they provide
3. Use a verified sender with `--from "Reports <reports@your-verified-domain.example>"`

## What this skill does

- Reads `RESEND_API_KEY` from the process environment only
- POSTs a JSON request to the fixed endpoint `https://api.resend.com/emails` with redirects disabled
- Prints a one-line confirmation with the Resend message ID
- Defaults to dry-run unless `--send` is present
- Validates basic recipient address shape before sending
- Enforces `RESEND_ALLOWED_TO` for real sends; fail-closed if it is missing
- Prints body byte length and SHA-256 prefix in dry-run; use `--json` on both dry-run and send for full body-hash comparison after API acceptance. This is not a pre-send hash-binding gate.
- Supports `--json` receipt output so automation can compare the reviewed body hash to the send receipt and capture `resendId` without scraping human text

## What this skill does NOT do

- Does not read or manage email (this is send-only)
- Does not read local files or support `--body-file`; `--input-json-stdin` reads message fields from stdin
- Does not write any files
- Does not intentionally make network calls other than the fixed `https://api.resend.com/emails` request; redirects are disabled with `redirect: "error"`
- Does not auto-update
- Does not support attachments in this version

## Output

Human-mode success text echoes the subject, which may contain CR/LF and produce misleading extra log lines; it also omits cc/bcc. Prefer `--json` receipts for review, logging, and automation. Subject CR/LF is not rejected by this script, so header handling remains with the provider; this is a documented limitation, not a demonstrated send-gate bypass.

On success:
```
sent to you@example.com (subject: Hello) - resend-id: c8f43f2a-...
```

With `--json`, dry-runs and sends emit parseable JSON. Successful real sends include `sent: true`, `bodySha256`, `bodySha256Prefix`, and `resendId`. These confirm API acceptance, not delivery to the recipient; verify delivery status in the Resend dashboard. Compare the full `bodySha256` in the dry-run and send JSON receipts to check body equality after acceptance; the human-mode success line carries no hash, and the script does not enforce a pre-send hash binding.

On failure, clear error on stderr with a non-zero exit code.

## Troubleshooting

- **"RESEND_API_KEY not set"** - create one at https://resend.com, check current pricing/limits, and export `RESEND_API_KEY` in the process environment
- **HTTP 401** - a sending API key may be missing, invalid, deleted, or inactive; check the returned error name/message and account key status
- **HTTP 403** - a sending domain may be unverified, or the key/account may lack permission for this send; check the returned error name/message and dashboard. On Windows, a Node.js cleanup assertion may appear after a 403 exit; this is cosmetic and does not indicate a successful send.
- **HTTP 422** - request parameters may be missing or invalid; inspect the returned error name/message rather than assuming a domain-verification issue
- **HTTP 429** - rate limited; check https://resend.com/pricing or the Resend dashboard for current limits
- **HTTP 5xx** - Resend/server-side failure or ambiguity; if the request may have reached Resend, check the dashboard before retrying to avoid duplicate sends.
- **Network error or timeout** - transient, but a network/timeout/read error after the request was sent does not prove the email was not delivered. Check the Resend dashboard before retrying to avoid duplicate sends.
- **Ambiguous post-request exit or missing/truncated receipt** - an output/stdout failure or nonzero exit after the request may occur after API acceptance. Do not infer that the send failed or retry automatically. Reconcile the send in the Resend dashboard before retrying to avoid duplicate sends; if the outcome remains uncertain, stop.

## Sample output

Sanitized representative output for eval/review checks:

```text
$ node scripts/send.mjs --to "you@example.com" --subject "Hello" --body "Hi there"
--- DRY RUN: request would be sent ---
note: add --send to perform a real send after explicit approval.
body: 8 bytes, sha256:8328c36d18b7
WARNING: RESEND_ALLOWED_TO is not configured. Real sends will fail closed until an allowlist is set.
POST https://api.resend.com/emails
Authorization: Bearer [redacted]

{
  "from": "onboarding@resend.dev",
  "to": [
    "you@example.com"
  ],
  "subject": "Hello",
  "text": "Hi there"
}

$ node scripts/send.mjs --send --to "you@example.com" --subject "Hello" --body "Hi there"
error: RESEND_ALLOWED_TO must be set for real sends. Refusing --send without a recipient allowlist.

# If a real-send refusal names a missing allowlist or API key, stop.
# The operator must provision approved process settings separately; do not combine
# an allowlist change with a send or retry merely to get past the refusal.
```

## Required checks before publishing/updating

Minimum no-send checks (replace `<skill-dir>` with the installed skill directory):

```powershell
node --check "<skill-dir>/scripts/send.mjs"
node "<skill-dir>/scripts/send.mjs" --help
node "<skill-dir>/scripts/send.mjs" --to "test@example.com" --subject "Smoke" --body "Hello" --json
node "<skill-dir>/tests/run-resend-send-tests.mjs"
```

The smoke command above must remain a dry-run: do not include `--send`. Real sends require separate explicit approval for the exact recipient headers, subject, and body plus an allowlist.

## Account limits

Resend pricing and free-tier limits can change. Check the current Resend dashboard/pricing page before relying on a specific daily/monthly quota or paid-tier price. New accounts commonly support quick testing from `onboarding@resend.dev`; use a verified domain/sender for production-style mail.

## Changelog

Latest two entries:

- `1.0.28`: Clarify dashboard reconciliation before retrying ambiguous post-request exits or missing/truncated receipts, including output failure after possible API acceptance; remove stale review-status wording. Documentation only; runtime and tests unchanged.

- `1.0.27`: Correct provider status guidance and clarify operator-only allowlist provisioning, dry-run eligibility, stdin/file boundaries, and subject/log limitations with JSON-receipt preference. Documentation only; runtime and tests unchanged.

Full changelog: `references/changelog.md`.
