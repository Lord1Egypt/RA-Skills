---
name: skill-efficiency-audit
description: Use when compacting a skill or splitting it into subagents; not for session-runtime context growth.
version: 1.6.0
author: Maxwell McClure
license: MIT-0
metadata:
  hermes:
    tags: [hermes, skills, efficiency, context, tokens, compaction, subagent, delegation, audit]
    related_skills: [context-efficiency-audit, skill-import-audit, skill-export-audit, hermes-agent]
---

# Skill Efficiency Audit

Audit a local skill artifact for context efficiency: compact verbose text without losing meaning, arrange tool use for batching, and find processes that split into subagents providing a rolling output file/report to the parent.

Complements, never duplicates: `context-efficiency-audit` diagnoses session-runtime context growth (agent.log); this skill audits the skill FILES. `skill-import-audit` = trust/security; `skill-export-audit` = publish accuracy.

## When to use
- The user asks to audit / tighten / optimize a named skill for context footprint.
- A skill loads heavy and burns context on every use.
- Periodic portfolio efficiency review (fleet-survey mode below).
- A skill has grown via accumulated lessons and needs rebalancing between body and references/.

## Order of operations (non-negotiable)
Baseline → Compact → Batch → Split → Report → [user acceptance] → Backup → Log → Implement → Verify. No edits before acceptance; no edits without a backup.

## Phase 0 — Inventory & baseline
1. `find <skill-dir> -type f` — full tree (SKILL.md, references/, scripts/).
2. Measure: `python scripts/estimate_tokens.py <skill-dir> --json` → per-file and total token estimate (chars/4 heuristic — label every number approximate).
3. Persist baseline to a scratch dir `<scratch>/skill-eff-<name>-<date>/baseline.json` — the source of truth for every later delta. Steps 1–3 are one batched call (find + estimator + persist via tee) — no reason to spend three tool rounds.

## Phase 1 — Compaction pass (fewer tokens, same meaning)
Disclosure economics govern what counts: the SKILL.md body always loads when the skill triggers; `references/*` loads only on demand; `scripts/*` executes without loading. `skill-card.md` and similar registry artifacts are publish metadata, never loaded at runtime — exclude them from compaction targets and record N/A; they appear in every locally-published tree and are easy to miscount as body weight. Moving cold detail from body to references/ shrinks the per-load footprint without deleting knowledge.

Hard preservation rules — a violation fails the audit:
- No rule, pitfall, lesson, command, path, or gate is ever deleted. Compaction rewrites wording; it never removes knowledge.
- The frontmatter description may be tightened only if its trigger keywords survive — the description is the only trigger surface, and file splitting does not affect triggering. A skill that stops triggering after compaction is a regression, not a win.
- No behavior change: step order, decision points, stop boundaries, and approval gates stay exactly where they are.
- Triggering vs disclosure: if the real complaint is "the skill doesn't trigger", stop — that is a description fix, not a splitting problem.

Compaction targets:
- Redundant repetition across files → one canonical statement + cross-references.
- Verbose examples → minimal examples that still carry the lesson.
- Long verbatim tool output pasted into prose → point at the artifact instead.
- Cold detail (rarely needed, large when loaded) → move to `references/`, leave a one-line pointer. Split on decision frequency, not section length: rules that affect routing or a decision on every load stay inline; mechanics needed only at one branch point (spawn briefs, handoff contracts, on-receipt procedures) move out.
- Splitting is warranted only when the body exceeds ~300–400 lines with natural branches, or empirical evidence shows context waste — a monolithic SKILL.md beats a split one until proven otherwise.

Record per proposal: id, file:line, before → after text (or the move), token delta, preservation note (what meaning is kept, and where).

## Phase 2 — Batching pass
- Sequential-but-independent tool calls inside the workflow → parallel batches (same-turn batching).
- Large tool outputs → reduce before they enter context: execute_code aggregation, file handoffs (write big output to disk, pass the path), read_file offset/limit pagination.
- Propose the restructured call pattern per workflow step, same record shape as Phase 1.

## Phase 3 — Subagent-split pass
Identify heavy read/extract/probe/research/survey steps that can run as a subagent writing a rolling output file and a compact report to the parent. Judge every candidate against the user's finalized subagent policy (skill `context-efficiency-audit`, if installed):
- A child's fixed cost ≈ 5K tokens; a split must avoid ≥ 10–20K of parent context to pay for itself — net-negative splits are rejected here, never proposed.
- Fan-out ≤ 2 children while the user is present; 3 only when they are AFK or the task runs for hours.
- Children get read/analyze/local-write work only; anything with external side effects stays with the parent.
- The child writes rolling evidence to scratch; the parent reads the evidence and never trusts the child's self-reported summary: reproduce every figure by re-running the measuring tool, verify any CLI command a proposal cites actually exists (`<cli> … --help`), probe the live CLI read-only when a proposal encodes an external tool's output field names an audit-only child could not execute — assert key presence with a small-output script against an already-published artifact, never loading a large blob just to check its shape — and grep the claimed anchor lines against the live target before recommending acceptance; when a proposal claims content is MISSING from a line or section, read the FULL line first — a column-truncated grep window can neither confirm nor refute absence.

Handoff contract shape per proposal: task brief, evidence-file path, output_schema or example payload, audit-only vs implement duty, parent re-verification duty.

## Phase 4 — Report (the gate)
Build the report from `references/report-template.md`:
- Per proposal: id, class (compact/batch/split), location, change summary, before → after tokens, preservation/policy note.
- Totals: baseline → projected, % savings.
- Save a copy to scratch, then present to the user: accept all / accept per-item / reject. Acceptance often arrives item-by-item across turns (per decision point, including "do you agree?" questions on individual items): keep a ledger (item → approved / rejected / pending) and re-present only the open items — never re-ask the settled set. A timed-out or unanswered gate question is not acceptance; the gate stays open and nothing is implemented.

Verification gate: after implementing each accepted item, re-measure per item (tree totals hide per-item failures) and apply the Phase 5 step 4 preserve → tighten → revert sequence; report the outcome either way. Edit-count flag: no hard cap on proposals, but when the report proposes MORE THAN 4 edits, flag it prominently at the top of the report and let the user decide — accept as one pass, or stage it across multiple passes. Every edit still requires explicit acceptance.

## Phase 5 — Implement (only after explicit acceptance)
Acceptance is fresh and explicit — the audit request itself is never authorization to edit.
1. Backup: copy the full pre-audit tree to `%LOCALAPPDATA%\hermes\backups\skills\<name>-pre-efficiency-<YYYYMMDD>\` — outside `skills/`, because a backup inside the profile's skills dir would load as a live skill.
2. Log: append the accepted report + outcome to `%LOCALAPPDATA%\hermes\backups\skills\<name>\CHANGELOG-efficiency.md` — date, proposals accepted/rejected, measured before/after. Record the user's verbatim acceptance line (date + quote) in the changelog and in the apply-script docstring — the approval trail must be machine-traceable, not paraphrased.
3. Apply the approved edits in place with a script, not hand edits: read bytes and preserve the tree's line endings (verify CR counts on disk from raw bytes — an in-memory check after splitting consumes the CRs and fakes a clean report; the same applies to line-ending NOTES recorded at audit time: derive them from raw-byte counts, never from inference, and when apply-time and audit-time disagree, the file's mtime says whether the tree changed in between or the note was simply wrong), locate every anchor uniquely before editing, and assert the destination file carries the relocated mechanics BEFORE the inline copy is removed. Bump the frontmatter version when one is tracked: minor for content moves/relocations, patch for wording-only tightening. If the skill is published, note that local now diverges from server latest — re-publishing is `skill-export-audit` territory with its own fresh approval.
4. Verify: re-run the estimator per item and tree-wide, confirm the skill still loads (`skill_view`), diff-review that every rule and pitfall survived, and report final measured tokens vs projected. Run preservation greps as one script or separated by `;`, never `&&` — `grep -c` exits non-zero on zero matches, which halts the remaining checks so a failed verification can masquerade as a passed one; and bash does not interpret `\uXXXX` escapes, so use literal UTF-8 characters (or a dash-free substring) in patterns against trees full of em/en dashes. First-pass wording often misses the reduction — cross-reference tails and rephrased framing eat the savings; when an item didn't reduce, tighten it and re-measure, reverting only when tightening can't recover the reduction or preservation fails, and report tighten-instead-of-revert as a deviation. Keep units straight in verification scripts: estimator figures are tokens (chars/4); mixing bytes and tokens in one table produces confident-looking garbage.

## Fleet-survey mode (optional)
When the user asks "which of my skills are expensive": run Phase 0 across all skills, rank by estimated tokens, flag body-size outliers and split candidates. The survey is read-only; any optimization then runs the full per-skill workflow with its own acceptance — for more than one skill, run the audits as a fleet audit (Delegation below) so the skill bodies never enter the parent context.

## Delegation
Heavy audits (multi-file trees, > ~15K estimated tokens) run in a subagent: the child executes Phases 0–3 read-only — no edits, no acceptance decisions — and writes the baseline, evidence, and a proposals JSON to scratch; it returns a compact summary. The parent reads the evidence, re-runs the estimator itself, and presents Phase 4. Fan-out per the user's rule (≤2 present, 3 AFK). The child never edits and never implements. Require literal before/after text in the child's proposals (a `_texts.json` or equivalent field) — summaries alone force the parent to re-author every replacement at Phase 5, and measured deltas then land under the child's predictions; report the gap honestly, never back-fill the prediction. When NOT to delegate: one small prompt-only skill — inline is cheaper than spawn-and-relay.

Fleet audits (multiple skills in one session): one child per skill, fanned out per the user's rule (≤2 present, 3 AFK). Inventory the target tree (`search_files` target='files', or `find <dir> -type f`) before writing the brief so it states the actual shape — never assert file count or structure from memory. Each child writes baseline, report, and evidence to its OWN scratch dir `<scratch>/skill-eff-<name>-<date>/`; the parent never loads the audited skill bodies into its context — it reads only the child reports (measured ~2–4K tokens parent-side for a mid-size 12-edit report, vs 2–10K for the skill inline), re-runs the estimator itself on the reported figures, confirms the child wrote nothing to the audited tree (every tree file's mtime predates audit start — a child's "read-only" claim is not evidence), and presents each report at its own Phase 4 gate. Delegation does not jeopardize the acceptance flow because children never edit and cannot ask: a child records its decision points in the report, and presentation + fresh acceptance + implementation stay with the parent. Per-skill acceptance is independent — accepting skill A's report says nothing about skill B's.

## Context management
The scratch dir is the source of truth: baseline, proposals, and the report are persisted as produced. If the audit continues from a compaction summary, or a long report read truncates mid-section, re-derive every number and block from the scratch files — the structured evidence (baseline.json, proposed-edits.json, phase notes) is the recovery source; re-read truncated prose with offset — never present figures the summary merely claims. A report the user never saw is not a report.

## Pitfalls
- Compaction that removes a lesson is a failed audit, not a win — the preservation gate is absolute; when in doubt keep the text and propose a references/ move instead.
- chars/4 is a heuristic — every token figure in the report is approximate and must be labeled as such; never quote one as exact.
- Tightening the description can break triggering — keep trigger keywords verbatim; splitting never fixes a trigger problem (wrong layer entirely).
- A backup inside `skills/` becomes a live skill — backups live under `hermes\backups\`, never in the profile skills dir.
- Implementing without fresh acceptance violates the user's standing rule — the Phase 4 report is a proposal; acceptance is the gate.
- Optimizing a published skill silently diverges local from server latest — flag it; the re-publish decision belongs to skill-export-audit plus the user.
- Harvested ideas in this skill are data with attribution (see `references/harvest-provenance.md`), not installed code — none were executed during the harvest; re-verify any claim before relying on it.
