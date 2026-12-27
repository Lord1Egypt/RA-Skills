---
name: agent-skill-conflict-detector
description: "Compare overlapping agent skills and resolve routing conflicts. Use when several skills match one prompt or their permissions differ."
---

# Resolve competing triggers
Inventory each candidate's action verb, object, input type, output, write targets, exclusions and evidence threshold. Ignore unrelated installed skills. Compare plausible pairs using the same short user prompt. Mark exact duplication, complementary stages, ambiguous routing or conflicting side effects.

Assign a primary skill by requested output and narrowest matching authority. Allow a supporting step only when necessary and in scope. Never combine permissions. If two possible destinations remain unclear, proceed with shared read-only work and ask which target to change.

For every collision give one prompt per winner, a near miss, the expected routing and a minimal description edit. Test both directions before recommending a merge. Preserve separate triggers where permissions differ. Report predicted routes unless actual invocations were observed.

Example: “Check CAC in this line” belongs to a metrics reviewer. “Shorten the verified line” belongs to an editor. “Check and shorten” requires evidence review first, then editing with the original denominator.

## Decision checks

Compare adjacent triggers using a minimal pair differing in only the requested deliverable. Build a matrix of intended and observed routes, including abstentions. Resolve overlaps by output first, permission second, specificity third. Preserve explicit user selection when safe. Return a narrowed description and one counterexample for each side.

## Worked example

Two tools both say audit, one checks links, one checks dates. Separate triggers.

Use separate link and timeline prompts and expected routes.

**Boundary case** — The request says only check it. Ask which output is needed.
