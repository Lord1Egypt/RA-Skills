# Efficiency Audit Report: <skill-name> v<version>

Audit date: <YYYY-MM-DD> · Auditor: <parent session | child id> · Baseline: `<scratch>/skill-eff-<name>-<date>/baseline.json`

All token figures are **approximate** (chars/4 heuristic).

Edit-count flag: <N> edits proposed — <✅ ≤4: no flag | ⚠ >4 FLAGGED: accept as one pass or stage across passes — the user's call>

## Baseline

| File | Bytes | Est. tokens |
|---|---|---|
| SKILL.md | | |
| references/… | | |
| **Total** | | |

## Proposed changes

### P1 · compact · `SKILL.md:L<L>–L<L>`
- **Change:** <one-line summary, e.g. "fold install details into references/install.md">
- **Before:** <quoted original, or "—" for moves>
- **After:** <quoted replacement, or destination path>
- **Tokens:** <before> → <after> (Δ <±n>)
- **Preservation:** <what meaning is kept and where; confirm no rule/pitfall/lesson/command removed>

### P2 · batch · <workflow step>
- **Change:** <e.g. "steps 3+4 are independent → same-turn parallel batch">
- **Tokens/context effect:** <what stops entering the parent context, and roughly how much>
- **Preservation:** <ordering/dependency check>

### P3 · split · <heavy step>
- **Child contract:** brief: <…> · evidence file: `<scratch>/…` · output_schema: <schema or example payload> · duty: audit-only | implement · parent re-verifies: <decisive check>
- **Policy check:** fixed cost ≈ 5K vs avoided parent context ≈ <n>K → pays: yes/no
- **Tokens/context effect:** <…>

(…one entry per proposal; no hard cap — see the edit-count flag above)

## Totals

| | Est. tokens |
|---|---|
| Baseline | |
| Projected after accepted changes | |
| Savings | ±% |

## Decision (user)

- [ ] Accept all
- [ ] Accept per-item: <ids>
- [ ] Reject all

Acceptance date/time: <…> — fresh, explicit; the audit request is not authorization.

## Implementation record (post-acceptance)

- Backup: `%LOCALAPPDATA%\hermes\backups\skills\<name>-pre-efficiency-<YYYYMMDD>\`
- Change log: `%LOCALAPPDATA%\hermes\backups\skills\<name>\CHANGELOG-efficiency.md`
- Verification gate results: per accepted item — tokens reduced? preservation check passed? reverted items: <ids or none>
- Final measured tokens: <n> vs projected <m> · skill still loads: yes/no · version bumped: <old → new>
