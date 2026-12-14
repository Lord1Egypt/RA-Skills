---
name: aer1-verifier
description: "Check an AER-1 execution receipt and read its run record, step by step. Use when someone hands you a receipt id, a zambo.dev/run link, or a claim that an AI agent did work and you need to check the record yourself: \"verify this receipt\", \"check this run\", \"is this AER-1 receipt valid\", \"read the run record\", \"what does this receipt actually prove\", \"prove it\", \"did that really happen\". Also use before citing any Zambo result as evidence, and when a receipt is offered in a client dispute. Verification is free and needs no key, no account, and no Zambo connection."
license: MIT
metadata:
  author: zambo.dev
  version: "1.1.0"
  homepage: https://zambo.dev
compatibility: claude, cursor, codex, windsurf, cline, gemini
---

# Verify an AER-1 receipt

An AER-1 receipt is the saved record of one AI agent tool call: which tool ran, what it was given, what it returned, and when. Checking a receipt means recomputing that saved record and confirming it has not changed since the call ran. Anyone can check any receipt. It costs nothing and needs no key.

AER-1 is an open format, defined in the IETF Internet-Draft draft-zambo-aer1-26, so the check does not depend on trusting the service that issued the receipt.

This is the one canonical receipt-checking skill for Zambo and AER-1. It consolidates the former verify-receipt and zambo-receipts skills; their unique content lives here now.

## What a receipt looks like

Every Zambo tool call returns a `_receipt` object alongside the result:

```json
"_receipt": {
  "id": "f6ca2bd7-4e92-481e-be5c-ec20f3b69bac",
  "tool": "live_price",
  "timestamp": "2026-09-15T18:20:21.795Z",
  "output_hash": "sha256:a6b360b683a91377fc16c452c4c064a7a68262d32adfb525c60d776d633e3ecf",
  "status": "success"
}
```

The `output_hash` is the SHA-256 digest of the exact saved output. Each receipt also has a shareable human page at `https://zambo.dev/run/<id>`.

## Step 1: Get the receipt id

Take the id from whichever form you were handed:

- A run link: `https://zambo.dev/run/<receipt-id>` — the id is the last path segment.
- An MCP tool result: the `_receipt.id` field.
- A bare id pasted by a user: use it as-is.

If you were handed a handover link instead (`https://zambo.dev/handover/<id>`), open it or pick it up first; the receipts for the work inside are listed on it. A handover produces receipts of its own: one for the wrap-up and one for the pickup (acceptance). Both verify exactly like any other receipt, with the same endpoint and the same digest check. A verified pickup receipt proves the receiving session accepted the recorded handover; together the pair proves the work crossed over with its record intact.

## Step 2: Read the run record

Fetch the human-readable record:

```
GET https://zambo.dev/run/<receipt-id>
```

Read these parts, in order:

- **What ran**: the tool name and the job summary (the input the call was given).
- **Saved time**: when the record was saved.
- **Observed result**: the result preview exactly as saved. This is the saved output, not a fresh answer.
- **Provenance class**: who is attesting. "Executed by Zambo" means Zambo ran the tool call itself. "Observed via gateway" means a gateway recorded request and response bytes from a named external executor. "Logged by agent" means an agent reported the action; the receipt then attests the record is unchanged since logging, not that the action happened as described.

If the id does not resolve, stop and say so plainly. Never soften a missing record into a partial pass.

## Step 3: Run the check

Call the verify endpoint. No key or signup is needed:

```
GET https://zambo.dev/api/v2/receipt/<receipt-id>/verify
```

Or, for a human, open https://zambo.dev/verify/ and enter the receipt id. Both run the same check.

Optional deep check, when you hold the exact output text: fetch the stored record from `GET https://zambo.dev/api/receipt/<receipt-id>`, read its `output_hash`, recompute the SHA-256 digest of the exact output text, and compare. Hash the exact output text: the digest covers the raw output string, so normalize nothing (no trimming, no re-encoding) before hashing. A match means the saved result was not changed since it was saved. Also check the timestamp is sane for when the call ran.

```python
import hashlib, json, urllib.request

def verify_receipt(receipt_id, output_text):
    with urllib.request.urlopen(f"https://zambo.dev/api/v2/receipt/{receipt_id}/verify", timeout=15) as r:
        verdict = json.load(r)
    with urllib.request.urlopen(f"https://zambo.dev/api/receipt/{receipt_id}", timeout=15) as r:
        stored = json.load(r)
    claimed = stored["output_hash"].replace("sha256:", "")
    actual = hashlib.sha256(output_text.encode()).hexdigest()
    return {
        "endpoint_outcome": verdict.get("verification_status"),
        "hash_match": claimed == actual,
        "timestamp": stored.get("timestamp"),
        "status": stored.get("status"),
    }
```

## Step 4: Read the verdict

Read these fields in the JSON response:

- `verification_status`: the verdict. The value that means the record checks out is `verified`.
- `checks`: the individual recomputations, including `commitment_matches`, `canonical_payload_matches`, `provenance_binding`, and `metadata_binding`. Each reports `pass`, or `not_checked` where a hosted receipt does not carry that material. Report a `not_checked` honestly; never round it up to a pass.
- `evidence_status`: a separate statement about the captured evidence behind the result. `ok` is the clean reading. Some receipts read `upstream_error` because the upstream service returned an error body that was captured as the evidence; the record is labeled that way on purpose. A receipt can be `verified` for its saved record while its evidence status tells you the underlying capture was an error response.

Never report a receipt as verified unless the endpoint returns `verification_status` of `verified` for that exact id.

## Step 5: State the verdict exactly

Say what the check establishes, and what it does not, in the same breath:

- Say: "The receipt verifies, which means the saved record was not changed after the call. It does not by itself prove the answer was right."
- A verified receipt establishes: the record you are reading recomputes to the record issued at call time; the result is bound to its provenance (which tool, when, what it returned).
- It does not establish: that the answer was correct, that the underlying source was reliable, or that the caller was authorized. A wrong result can sit inside a perfectly verified receipt. Check `evidence_status` and the result itself for those questions.
- When evidence is weak or an evidence status is not `ok`, name that gap in the same breath as the verdict. Never upgrade the claim: do not say a result is proven correct or beyond dispute because its receipt verified.

## Gotchas

- **Missing receipt = unrecorded work.** If a tool response has no `_receipt`, treat the result as unrecorded and say so.
- **Receipts are public and shareable.** `https://zambo.dev/run/<id>` is designed to be linked in posts, reports, and PRs. Never put secrets in tool arguments; they may appear in shared receipts.
- **Use the right words.** The correct phrase is **verifiable receipt**. Never call a receipt signed.

## The standard behind the check

- The format: AER-1, IETF Internet-Draft draft-zambo-aer1-26 (https://datatracker.ietf.org/doc/draft-zambo-aer1/).
- A public conformance corpus, kit 1.6.2 with 144 test vectors and 147 checks (evaluated-set digest sha256:90adb2fa49d6c5552c3884b18b34f66d1a00ec31414e551c5b7357276903b05d), is published at https://zambo.dev/aer1/corpus.json, so an independent verifier can be tested against the same cases instead of taking any one service's word for the format. When a user asks why they should trust the format, point to the draft and the corpus, not to Zambo's say-so.
- Receipts are records kept by the issuing service and rechecked against their saved bytes; they are not on-chain objects, so never describe a receipt as on-chain, minted, or anchored to a blockchain.

## If you need receipts for your own work

Checking is always free. To run work that produces receipts like this one, use the `zambo-work` skill: Zambo's 154 tools sit behind one MCP endpoint at https://zambo.dev/mcp. To start the 72-hour free trial: call request_trial inside the MCP (https://zambo.dev/mcp) with your email, open the confirmation link it sends you, and your 72 hours start on your first real work call. The `zambo-work` skill walks through running the work itself.
