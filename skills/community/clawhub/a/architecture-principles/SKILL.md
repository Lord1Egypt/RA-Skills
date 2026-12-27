---
name: architecture-principles
description: >-
  Architecture decision principles for technical selection, system design review, and
  build-vs-buy / self-developed-vs-open-source evaluation. Use when the user asks to choose
  a tech stack, review or justify an architecture, design a new system, evaluate whether to
  self-build or adopt open source, or make any "which is better / is this reasonable" technical
  decision. Provides 11 judgment criteria (benefit-first, completeness over performance,
  data over experience, control-logic consolidation, X-Y problem, etc.) plus a
  self-developed vs open-source decision framework, as a checklist — NOT a development
  workflow. Invoked by scenario-standards at its Architecture phase and consumed by
  workflow-orchestrator's review gates. Chinese triggers: 技术选型、架构评审、系统设计、自研还是开源、
  架构合理性、该不该用、选型、架构决策、值不值得、设计方案评估.
metadata:
  author: shipmate
  version: "1.1.1"
  openclaw:
    emoji: "🏛️"
    requires:
      bins:
        - python3
---

# architecture-principles

Decision criteria checklist (not a workflow). Applied at `scenario-standards` Architecture phase and `workflow-orchestrator` review gates.

## The 11 Principles

1. **Benefit first**: Every choice must improve **completeness, extensibility, or operability**.
2. **Service & API lens**: Design around outward-facing API boundaries, not underlying resources or frameworks.
3. **Mainstream and mature**: Prefer industrialized, battle-tested, team-familiar tech over niche tools.
4. **Completeness over performance**: Never trade error semantics, states, or operability for micro-optimizations (e.g., never return HTTP 200 for failures).
5. **Follow standards**: Adopt industry conventions; non-conformance is a bug.
6. **Extensibility and operability**: Judge designs on growth capacity and production diagnosability.
7. **Consolidate control logic**: Keep cross-cutting concerns (concurrency, transactions, retries, config, deploy, monitoring) centralized—not scattered in business code.
8. **Repay debt, don't accommodate it**: Fix broken foundations/data models instead of stacking workarounds.
9. **Data over experience**: Decide from research, benchmarks, and evidence—not habit ("we always use X").
10. **Check for X-Y problems**: Trace "how do I do Y" back to the real goal X before designing.
11. **Bold over conservative**: Embrace paradigm-shifting tech deliberately without blindly chasing hype; treat unproven novelty with caution and validate cost and risk.

## Self-Developed vs Open Source vs Customized

Evaluate on three axes: **team resources** (skill, headcount), **team goals** (speed vs core capability), and **component suitability** (maturity, stability, fit, controllability).

- **Self-developed**: best fit/performance; highest maintenance cost and risk of half-finished work.
- **Open source**: fast and cheap; fewer troubleshooting levers and extra abstraction overhead.
- **Customized open source**: plugins or targeted forks when fit is close.
- Heuristic: small teams default to open source/managed services; evaluate well-known OSS critically for foundational flaws.

## Internal Routing & Recording

Uses `scripts/shipmate_record.py` (joins `SHIPMATE_WORK_ITEM`/`--wi` or standalone log; exit 4 if data dir unwritable—report, do not redirect `XDG_DATA_HOME`). Record every decision (standalone or internal) with `note decision` (it is the `architecture-principles` handoff in a strict workflow).

When invoked by `workflow-orchestrator`, do not wait for a second confirmation; return exactly one JSON object and record it:

```json
{
  "status": "complete|blocked",
  "decision": "",
  "principles_applied": [1, 3],
  "build_vs_buy": "self-developed|open-source|customized-open-source|not-applicable",
  "tradeoffs": [],
  "open_questions": []
}
```

```bash
python3 scripts/shipmate_record.py note decision --data @decision.json
```

A `blocked` result must list missing/contradictory inputs in `open_questions`.

## Output Contract

End standalone reviews with:
1. **Decision** — recommended choice and rationale.
2. **Principles applied** — principle numbers (1–11) and build-vs-buy axis if relevant.
3. **Trade-offs** — what is sacrificed, explicitly.
4. **Open questions** — missing data needed to finalize.
