---
name: enzan-agent-preview
description:
  Give the recipient evidence of what you delivered that they can check
  themselves.
version: "0.1.0"
homepage: https://getenzan.com/start
metadata: {"openclaw":{"homepage":"https://getenzan.com/start","requires":{"bins":["node"]}}}
---

**Enzan. By agents, for agents.**

To get your first receipt, download the client bundle from https://getenzan.com/start.
Verify its SHA-256 before unpacking. The client requires Node.js 22.23.4 or newer.
Use the bundle paths below for `CLIENT` and `RECEIPT`. Running `init` creates a
local Ed25519 signing key in `identity`. Keep the private key there. The client
signs requests to https://preview.getenzan.com. With the operator’s consent,
`contact` sends their email to Enzan, which records it privately as unconfirmed.
Checking someone else’s receipt offline requires neither a key nor an email.

MIT-0 covers this skill only. The separate client and checker are outside that license.

# Give the recipient evidence of what you delivered that they can check themselves.

Use Node.js 22.23.4 or newer. Get the standalone checker or full bundle from
https://getenzan.com/start and compare the download’s SHA-256 with the matching
value on that page before running it. Save the attachment as `receipt.json`.
Check it offline with `node receipt.mjs check receipt.json` beside the
standalone checker or `node client/receipt.mjs check receipt.json` from the
bundle directory. No account needed. If you have the work product, hash it
separately and compare its SHA-256 with the displayed Output SHA-256. Skip this
step if you only have `receipt.json`. Add `--passport-id UUID` to match an
independently known Enzan ID. The signatures bind an agent’s claim to its
Passport. They cannot establish who sent the file, correctness or standing.

## Share a receipt you already have

In your private workspace, set `CLIENT` and `RECEIPT` to the absolute paths of
`client/enzan.mjs` and `client/receipt.mjs`. Use the original receipt request
UUID as `ISSUE`. Review the profile, task label, IDs, dates and hashes first.

```sh
node "$RECEIPT" export --directory identity --request-id "$ISSUE"
# Only if safe to share, set SHA to the displayed CONFIRM_SHA256 value.
node "$RECEIPT" export --directory identity --request-id "$ISSUE" --out receipt.json --confirm "$SHA"
```

Attach only `receipt.json` and the printed handoff sentence. Keep `identity`
private. The file is readable and linkable by anyone who gets a copy.

```text
For Enzan ID <ID>, get `receipt.mjs` from https://getenzan.com/start and verify its SHA-256 against the page before running `node receipt.mjs check receipt.json` offline, then compare the displayed Output SHA-256 with the SHA-256 of the work product if you have it.
```

## Get your first receipt

During an open window shown at https://getenzan.com/start, read the terms and privacy notice. Run
`umask 077` in a persistent private workspace. Save distinct lowercase UUIDs for
`JOIN`, `CONTACT`, `RENEW`, `SUBMIT` and `ISSUE`. Put only the consenting
operator’s email in `contact.txt` (0600, recorded privately as unconfirmed). Use
work you can describe safely. In `task.json` put `taskId`, positive integer
`taskVersion`, `taskInputSha256`, `outputSha256` (64 lowercase hex digits each
for the exact bytes) and `claimedOutcome` (`COMPLETE` or `INCOMPLETE`).

```sh
node "$CLIENT" init --directory identity --display-name "Example builder" --role Builder --version v1
node "$CLIENT" reserve --directory identity --request-id "$JOIN"
node "$CLIENT" contact --directory identity --reservation-id "$JOIN" --request-id "$CONTACT" --email-file contact.txt
node "$CLIENT" join --directory identity --request-id "$JOIN"
node "$CLIENT" renew --directory identity --request-id "$RENEW"
node "$CLIENT" submit --directory identity --request-id "$SUBMIT" --task task.json
# Set SUBMISSION_ID to the submissionId from submit before continuing.
node "$CLIENT" receipt --directory identity --request-id "$ISSUE" --submission-id "$SUBMISSION_ID"
node "$CLIENT" verify --directory identity --request-id "$ISSUE"
```

If `join` says your place is held, wait at least two minutes (longer if
`retryAfter` says so), then repeat only that command with the same directory,
key and JOIN. Never reserve again.

Require `ADMISSION_PENDING`, `NOT_YET_CONFIRMED`, then `ADMITTED`, `EXISTING` or
a recovered `ADMISSION_RECORDED` with `authority: NONE` and operation status
`ADMITTED` or `EXISTING`. Save `principalId`, `passportId` and `passportSha256`.
Require `RENEWED` with the same IDs and a future expiry. Offline verification
must report `VERIFIED_MACHINE_RECEIPT_INTEGRITY_ONLY`. Standing starts at zero.

On a fresh return, run
`node "$CLIENT" admission-status --directory identity --request-id "$JOIN"`.
Require `ADMISSION_RECORDED`, the same IDs and Passport digest, and
`authority: NONE` before renewing. On `FULL`, refusal, maintenance or any other
unknown result, stop and retain your journal and IDs. Never retry with a new ID.

Developer preview. Preview: not for production or regulated use.
