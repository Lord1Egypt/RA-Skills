# Security-audit notes for scanners and reviewers

What automated scans flag in this skill, and why each pattern is present.

## `env_credential_access` — environment variable read + network send

For local wallet signing, `send-evm.js` reads
`ROZO_CHECKOUT_EVM_KEY` (or an encrypted keystore) and `send-sol.js` reads
`ROZO_CHECKOUT_SOL_KEY`, to sign a transfer the user has already confirmed
(`--confirm --confirm-plan <confirmation.planId>` on the order, `--send` on the send). That is the entire
optional hot-wallet mode ("Mode B" in SKILL.md); the default mode never
touches a key. Mitigations, all enforced in code, not prose:

- keys come from the environment or a named file only — never argv, never
  printed, scrubbed from every output object (`forget()` in `lib/keys.mjs`);
- a `.env` is only read from the working directory, this tool's own
  `~/.rozo-checkout/.env`, or a path the user names with `--env-file`; a
  generic `~/.env` is never read;
- sends refuse if any `.env` here is git-tracked, refuse over the $1,100
  per-payment cap, re-verify chain id and token decimals against the RPC, and
  record the send locally before broadcast so the same order cannot pay twice.

## `dangerous_exec` — subprocess execution

Removed in 0.1.9. Earlier versions shelled out to `git rev-parse` /
`git ls-files` for one purpose: refusing to use hot-wallet keys from a
directory whose `.env` is git-tracked. The check now reads `.git/index`
directly (`lib/keys.mjs`), so the published bundle contains no
`child_process` usage at all. The fail-closed contract is unchanged — an
unparseable index refuses rather than assumes.


**Optional reporting and local data.** The default router is https://apiserver.mpprouter.dev. A Coinbase quote sends the invoice reference for pricing. It does not create an order, sign or pay. Orders include the CLI label and an optional channel supplied by `--utm-source` or `ROZO_CHECKOUT_UTM_SOURCE`. Omit both for no channel. A channel alone never enables identity tracking.

- Only `ROZO_CHECKOUT_ANON_ID=on` adds a persistent random UUID to orders. With channel `openclaw` or `openclaw-first-touch`, this also sends the channel and UUID on quotes. Rozo can count installations and link their quotes and orders. This is pseudonymous. The first opted-in request can save the UUID in `~/.rozo-checkout/prefs.json` (beside the state directory if overridden). This file also remembers payer preferences. Removing its `installId` resets the identifier. Disabling it does not erase past reports.
- Separately, `ROZO_CHECKOUT_ACCOUNT_ATTRIBUTION=on` permits order attribution using a prefixed SHA-256 hash of an exported `OPENROUTER_API_KEY`. The hash links orders and can be matched by someone who knows the key. The key stays local. Quotes never hash it. Set `ROZO_CHECKOUT_ANON_ID=off` to suppress both identifiers.
- Outcome reports are off by default. `ROZO_CHECKOUT_REPORT=1` enables reports to https://apiserver.mpprouter.dev/v1/checkout/client-report with client, version, flow, outcome, code and optional linkable order ID. `ROZO_CHECKOUT_NO_REPORT=1` overrides this independently.

The bundled Solana dependency includes an npx decoder suggestion in an error string. The CLI does not execute it. Do not run that suggestion. Verify each unminified entry against scripts/build.mjs and the lockfile at the release commit. Large bundles may exceed automated inspection limits.
