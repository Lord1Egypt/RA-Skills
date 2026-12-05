# Resend Send Native Node Changelog

Full historical changelog for `resend-send-native-node`. SKILL.md intentionally keeps only the two latest version entries inline.

- `1.0.28`: Clarify dashboard reconciliation before retrying ambiguous post-request exits or missing/truncated receipts, including output failure after possible API acceptance; remove stale review-status wording. Documentation only; runtime and tests unchanged.

- `1.0.27`: Correct provider status guidance and clarify operator-only allowlist provisioning, dry-run eligibility, stdin/file boundaries, and subject/log limitations with JSON-receipt preference. Documentation only; runtime and tests unchanged.

- `1.0.26`: Isolate every regression child with an offline fetch preload and verify that unexpected network attempts fail the harness. Test-only correction; production send code unchanged, no new functionality.

- `1.0.25`: Clarify offline-test Node requirements and post-acceptance JSON body-hash comparison, remove the combined allowlist/send sample, and cover rejected fetch, HTTP errors, and request headers/body offline. Production send code unchanged; no new functionality.

- `1.0.24`: Clarify that a message ID confirms API acceptance, not recipient delivery; use neutral public wording for historical maintenance entries. No runtime change or new functionality.

- `1.0.23`: Clear the existing response timeout before reporting a body-read failure, and make the offline regression reject timer-cleanup diagnostics. No new functionality.

- `1.0.22`: Refuse confirmed-send output for malformed or missing message-ID responses, retain dashboard-before-retry guidance, and add offline regressions. No new functionality.

- `1.0.21`: Keep the existing send timeout active through response-body reading; add offline regression coverage, derive the short body hash from its full digest, and remove package-irrelevant metadata. No new functionality.

- `1.0.20`: Mirror the operator-controlled `RESEND_ALLOWED_TO` warning in CLI help and document 5xx retry ambiguity/support guidance. No send behavior change.

- `1.0.19`: Make `RESEND_ALLOWED_TO` ownership explicit: it is an operator-controlled, approval-scoped guard, and agents must not set or widen it merely to make a send succeed. No send behavior change.

- `1.0.18`: Clarify the flags table/help that required message fields may be supplied through `--input-json-stdin` instead of inline flags, so support handoffs do not steer arbitrary generated/user content through shell interpolation. No send behavior change.

- `1.0.17`: Add canonical `--input-json-stdin` agent invocation path for arbitrary reviewed message fields, document that agents must not shell-interpolate generated email content, add hostile metacharacter stdin regression coverage, and enforce fixed-endpoint no-redirect behavior with `redirect: "error"`. No real-send approval semantics changed.

- `1.0.16`: Add committed no-send regression coverage for `--dry-run --send` precedence and `cc`/`bcc` allowlist blocking before any API-key/fetch path. No send behavior change.

- `1.0.15`: Document the actual no-send publish/update checks, including the existing `tests\run-resend-send-tests.mjs` runner, so public update gates do not rely on a nonexistent self-test path. No send behavior change.

- `1.0.14`: Public package hygiene: generate the Resend API-key-shaped test sentinel at runtime so package scanners do not see a static key-shaped string in source; no send behavior change.

- `1.0.13`: Source maintenance: genericized a test subject, documented that `--dry-run --send` resolves to dry-run, and normalized SKILL.md line endings; no send behavior change.

- `1.0.12`: ClawHub publication/version refresh after JSON receipt fix; no additional runtime behavior change.

- `1.0.11`: Add `--json` structured receipts for dry-run and real send output so operators can capture stable subjects, body hashes, allowlist status, and `resendId` without scraping human text.

- `1.0.10`: Clarify explicit approval must cover all delivery/reply headers (`to`, `cc`, `bcc`, `from`, `reply-to`), subject, and body before real sends.

- `1.0.9`: Add explicit Node.js 18+ usage prerequisite and offline gate-regression tests for dry-run, allowlist fail-closed, missing-key fail-closed, HTML/reply-to payloads, unsupported body-file, invalid recipients, and help output.

- `1.0.8`: Soften public Resend account/default-sender wording to avoid stale pricing/free-tier/domain-setup assumptions.

- `1.0.7`: Fix no-allowlist sample output, document bare-recipient requirement and dry-run body visibility, add 30s send timeout, and warn to verify Resend dashboard before retrying ambiguous network/timeout failures.

- `1.0.6`: Add frontmatter version metadata, hedge rate-limit wording, document Windows 403 cleanup assertion behavior, and include sanitized dry-run/fail-closed sample outputs.

- `1.0.5`: Public package wording and metadata cleanup; send behavior remains dry-run-first with `--send` plus recipient allowlist required for real sends.
