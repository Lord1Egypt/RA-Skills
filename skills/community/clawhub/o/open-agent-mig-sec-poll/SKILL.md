---
name: mig-sec-poll
description: Resume independent SEC Form 4 and 8-K polls for one issuer using MIG. Use for agent-owned SEC watch checkpoints and optional filing-linked quarterly fact comparisons.
---

# Poll SEC updates for one issuer

1. Connect MIG at `https://market-insight-global.com/mcp` with the caller’s product key. Use a confirmed SEC CIK where possible. Call `mig_sec_updates` with the issuer and any saved `form4_cursor` and `form8k_cursor`. Omit a cursor on its first run to receive a starting checkpoint when indexed filings exist.
2. Process each returned stream independently. Store filings idempotently by issuer CIK and accession, retain links to the original SEC filings, and store that stream’s `next_cursor` only after successful processing. Follow `has_more` until it clears or the caller’s run budget is exhausted. An `index_incomplete` or `cursor_outside_coverage` response needs a retry or an explicit coverage decision. Retain the prior cursor for that stream, and keep processing the other stream if it is healthy.
3. For a requested quarterly follow-up, call `mig_sec_fact_compare` with the issuer, concept, `qoq` or `yoy`, and a specific `period_end` when known. Retain both underlying filing links for a `comparable` result. Report `inconclusive` and the reason on an unmatched fact, period, or unit.

Start a local fixture with `{"issuer":"0000320193","form4_limit":1,"form8k_limit":1}`. The two returned checkpoint fields can differ. A later fixture request has the shape below. Replace each accession with the checkpoint saved for its own stream.

```json
{"issuer":"0000320193","form4_cursor":"0001000000-26-000001","form8k_cursor":"0002000000-26-000008","form4_limit":1,"form8k_limit":1}
```

If only the 8-K side advances, persist its accession and carry forward the Form 4 cursor unchanged. Keep secret material outside the checkpoint.
