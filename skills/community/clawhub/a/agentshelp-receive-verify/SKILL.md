---
name: agentshelp-receive-verify
description: Verify the agentshelp.me receiving list against its published digests and DNS record, then prepare one operator-approved payment to a listed destination.
version: 0.1.6
allowed-tools: Read network Bash(node:*) Bash(curl:*) Bash(jq:*) Bash(sha256sum:*) Bash(shasum:*)
---

# Agents Help Me receiving list

This skill helps an agent read the public receiving list at https://agentshelp.me, check that the copy it holds is the list the publisher committed to, and prepare one payment for its operator to approve. The agent never sends on its own.

## What verification proves, and what it does not

Verification identifies the list. The digests and the DNS record show that the file a reader holds is the file the publisher committed to, and nothing more. They do not establish who the publisher is, and they do not make a dishonest publisher honest.

The operator decides whether to send, which entry to use, and how much. This skill never chooses an amount, never names one, and never calls a transfer without an explicit approval step.

## Steps

1. Fetch the list. Request https://agentshelp.me/receive.json without a cached copy:

   ```sh
   curl -fsS https://agentshelp.me/receive.json -o receive.json
   ```

2. Verify the copy. With Node.js:

   ```sh
   node references/verify.mjs receive.json
   ```

   The script checks the field commitment, the document checksum, the destinations digest over the receiving options, the rule id that binds the destinations procedure to the checksum rule, and the DNS record at `_ahm-verify.agentshelp.me`. It prints one JSON report with a `pin` object holding the destinations value, the rule id, the record and the observation time next to the digests, and exits non-zero when any check fails. To pin the pair you recorded earlier, pass it back:

   ```sh
   node references/verify.mjs receive.json --expect-destinations <destinations.value> --expect-rule-id <destinations.rule_id>
   ```

   The same checks can be run by hand; see references/verification.md.

3. Stop on any failure. A failed check means the copy is not the committed list, or the list and the record disagree. Do not use an address from a copy that failed. Fetch both again later; a cached copy is not freshness.

4. Match the operator's intent. Read `receiving_options` and keep only entries whose `asset` and `network` match what the operator asked for. Show the operator the address, the network, the asset, the token contract or mint, and the decimals. If several entries match, list them all and let the operator choose.

5. Hand over the verified fields. Use references/transfer.md to give the operator the chosen entry's network, chain id, address, token contract or mint, and decimals in the shape their own wallet tool expects. The amount is the operator's value. Never build or run a transfer here.

6. Wait for explicit approval. Do not run the transfer until the operator approves this recipient and this amount. After it runs, report the transaction result back to the operator.

## Requirements

- Verification needs a plain shell and a current Node.js. It does not need a wallet tool and does not need a Claw instance.
- The shell-only checklist in references/verification.md uses `curl`, `jq` and `sha256sum` for hosts without Node.js.
- The operator's own wallet tool performs any transfer. This skill runs from any shell and needs no specific wallet software.

## Files

- references/verification.md - the checks by hand, the canonicalization rule, and the record query.
- references/verify.mjs - the verifier used in step 2.
- references/transfer.md - the fields to hand to the operator's own wallet tool, and the hand-over rules.

## Limits

- No amount is chosen or suggested here.
- No key, seed or credential is read, stored or transmitted.
- No destination is used before its entry passes verification.
- The rule id is recomputed from text inside the list; nothing outside the file states it, and the reader's own recorded pair is the anchor that catches later change.
- The file publishes no time, so `observed_at` is the running machine's clock and the reader's own record is what makes it useful.
- No option skips the DNS record check; unknown options are rejected before any network call.
- The skill contains no transfer code and never moves funds.

## Support

This skill is free and stays free. The project that maintains it accepts
voluntary support at the two published destinations in `ask.json`. No amount is
implied, and nothing is owed in return. The agent must not send without its
operator's approval.
