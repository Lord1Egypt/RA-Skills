# Harvest Provenance

Design inputs for this skill, harvested 2026-12-08 via the skill-import-harvest workflow (registry search → inspect → dimension matrix → quality check). Query terms were minimal and generic ("skill efficiency audit", "skill compaction", "context token optimization", "prompt compression", "skill optimization", "subagent orchestration", "token budget audit", plus official-catalog variants). Harvest = data with attribution, not installed code — none of these skills was installed or executed during the harvest. Raw search/inspect evidence: scratch dir `skill-eff-search/` (transient).

## @akdira/skill-optimizer v1.1.0 (ClawHub, registry moderation: clean)

**Harvested:**
- Validation-gated edits — re-measure after each change; accept only if the metric improved (Phase 4 verification gate).
- Backup before edit (Phase 5 step 1; extended here to the full tree + user acceptance gate, which the source lacks).
- Edit pacing discipline — source had a ~4-edits-per-pass cap; adapted per the user (2026-12-08): no hard cap, the report instead flags >4 proposed edits and the user decides accept-as-one-pass vs stage-across-passes (Phase 4).
- Before/after diff report with per-edit rationale and a "no existing functionality removed" checklist (Phase 4 + report template).
- Continuous-improvement loop — run the skill on a real task, feed findings back (noted in Phase 5 verify step).

**Not harvested:** its 10-dimension quality rubric (scores general skill quality, not context efficiency — different axis); its auto-apply Mode 2 (edits without user acceptance — violates the user's standing rule).

## @samber/skill-progressive-disclosure-design v1.0.0 (ClawHub, registry moderation: none/unscanned)

**Harvested:**
- Triggering-vs-disclosure separation — the frontmatter description is the only trigger surface; file splitting does not affect triggering (Phase 1 preservation rules; Pitfalls).
- Disclosure economics — SKILL.md body always loads, `references/*` loads on demand, `scripts/*` executes without loading (Phase 1 framing).
- "Default: do not split" gate — monolithic beats split until ~300–400 lines + natural branches, or empirical context-waste evidence (Phase 1).

**Not harvested:** its `run_loop.py` tooling and `allowed-tools` frontmatter (Claude/OpenClaw-specific mechanics).

## @gold3bear/skill-vitals v1.2.0 (ClawHub, registry moderation: none/unscanned)

**Harvested:**
- Fleet-inventory shape — which skills load, what they cost in context, conflicts, unused (Fleet-survey mode).

**Not harvested:** its loader-detection mechanics (platform-specific).

## Rejected candidates (with reason)

- Runtime conversation-compression family — `context-compression` (muratcankoylan; also identical copies under leoyessi10-tech and marjoriebroad — one is a re-publish of the other), `token-compressor` (@theshadowrose, local-Ollama prompt pre-processing for paid APIs), `context-budget-analyzer` (@z-zihan, transcript budget analysis): all target session runtime, already covered locally by `context-efficiency-audit`.
- OpenClaw orchestration — `subagent-architecture` (@donovanpankratz-del), `complex-task-subagent` (@miyan1221), `subagent-orchestration` (@wahajahmed010): `sessions_spawn`-specific mechanics; the user's finalized subagent policy (in `context-efficiency-audit`) supersedes them for this workflow.
- `openclaw-skill-eeta-audit` (@281862066-a11y): CORE-EEAT quality/security audit — name collision only, nothing to do with context efficiency.
- `skill-compass` (@thomaszhou22): trigger-failure diagnosis — adjacent; its lesson (never weaken the description) is folded into Phase 1 preservation rules.
- skills.sh mass results (SQL/WAF/Azure/tax/readme "optimization"): code or domain performance optimization — irrelevant axis.

## Verification status

Procedural ideas only — no machine facts, no external claims, nothing executed. Registry verdicts recorded as found (advisory in both directions per skill-import-audit). If any harvested mechanic is later quoted as authoritative, re-inspect the source version first.
