---
name: citereceipt
description: Check that every figure in a draft (report, memo, answer, README) matches the source it cites before you hand it over. Use when you have written or edited text that contains numbers with links or citations, when the user asks you to fact-check, verify citations or "check the numbers", or before publishing research you compiled from web pages.
---

# CiteReceipt: check figures against their cited sources

Use the `citereceipt` CLI. It runs with `npx -y citereceipt` (Node 22+) and needs no API key.

## Workflow

1. **Audit the draft.** Save it as Markdown, then run:

   ```bash
   npx -y citereceipt audit draft.md --packets packets.jsonl
   ```

   The output lists:
   - **Sources unavailable:** blocked, disallowed by robots.txt, paywalled or empty. These sources were not read. Do not claim you verified them; find another source or say the figure is unverified.
   - **Not on the page:** none of the claim's figures appears on the cited page in any unit or scale. Treat it as wrong or mis-cited until you find the right source. It may also be a figure you calculated yourself, in which case say so in the text.
   - **No source cited:** the figure has no link of its own. Add a citation or mark it as an estimate.
   - **Needs judgment:** passages from the source that contain the figure, written to `packets.jsonl`.

2. **Judge each packet.** Print the rubric with `npx -y citereceipt rubric`. For each line of `packets.jsonl`, using only its passages, choose:
   - **supported:** same figure, subject, metric, unit and period;
   - **mismatch:** the passage gives a different value, unit, period or subject;
   - **unsupported:** the passage neither confirms nor contradicts the claim.

   Be strict. Write one line per packet to `judgments.jsonl`:
   `{"id": "c12", "verdict": "mismatch", "reason": "Source gives 3.8 cm per year, not mm."}`

3. **Record the verdicts.** Run `npx -y citereceipt record <receiptId> judgments.jsonl`. The receipt id is printed by `audit`.

4. **Fix the draft.** Correct mismatches, re-source or drop unsupported and not-found figures, and say plainly which figures could not be checked. Tell the user how many figures were checked, fixed and left unverified, and give the receipt id.

## Rules

- Never describe a figure as verified when its source was unavailable or the verdict is anything other than `supported`.
- If you hold licensed source text the tool cannot fetch, pass it in: `npx -y citereceipt verify --claim "..." --source-text-file source.txt`. Do not try to get around a block.
- The MCP server (`npx -y citereceipt mcp`) offers the same workflow as tools: `audit_report`, `verify_claims`, `record_judgments`, `get_receipt` and `check_source`.
