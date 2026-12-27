# Quantum Planning

**The planning layer for coding agents.** Turn a vague request into a machine-checked plan: requirements in EARS syntax, SDD or ODD strategy, TDD/EDD/verify-only task routing, dependency gates, evidence-backed completion, and a JSON CLI that agents can resume in any session.

No server, no API key, and no third-party Python packages. The runtime is standard-library Python; the skill is plain `SKILL.md` files.

[Install](#install) · [Why](#why-quantum-planning) · [Commands](#commands) · [Plan lifecycle](#plan-lifecycle) · [Repository layout](#repository-layout)

## Install

**For a coding agent** (Claude Code, Codex, Cursor, OpenCode, Gemini CLI and 70+ hosts):

```sh
npx skills add Cruz1122/quantum-planning --skill quantum-planning
```

**For the CLI** (optional, when you want `quantum-planning` on `PATH`):

```sh
pipx install 'quantum-planning==1.0.1'
# or:
uvx --from 'quantum-planning==1.0.1' quantum-planning --json '{}'
```

**From npm** (skill payload for `npx skills sync`):

```sh
npm install quantum-planning
npx skills sync
```

## Why Quantum Planning

Most agent plans are prose. Quantum Planning makes them state:

- **SDD or ODD, routed by signal.** Hard signals (public contract, migration, security, irreversible work, explicit spec) require requirements and design approval. Multiple phases or external acceptance get a spec. Local reversible work gets a micro-plan.
- **Tasks with a discipline.** Deterministic behavior goes to TDD with a recorded red/green run; sampled model behavior goes to EDD with a baseline and threshold; docs, config and packaging use verify-only.
- **EARS requirements.** Every requirement is parsed and validated, so vague "make it better" placeholders fail before a worker starts.
- **Evidence, not self-reports.** Completion requires observed commands, exit codes and results. Drift reopens stale evidence and forces dependent checks.
- **Inline or delegated execution.** One coordinator tracks claims, launches, timeouts, retries, and retirements. Any stable worker ID can resume a claim later.
- **Persistent plans.** Plans and rendered `spec.md` / task Markdown live under `~/.local/state/plans`; no database to run.

## Quick start

```sh
# Discover commands and fields
python3 ~/.agents/skills/quantum-planning/scripts/plan.py --json '{}'

# Classify the request
python3 ~/.agents/skills/quantum-planning/scripts/plan.py classify --json \
  '{"signals":{"hard":[],"soft":["three-modules","multiple-phases"]}}'

# Create a plan with requirements, acceptance and tasks
python3 ~/.agents/skills/quantum-planning/scripts/plan.py init --json '{
  "key": "safe-divide",
  "title": "Reject division by zero",
  "signals": {"hard": [], "soft": []},
  "spec": {
    "outcome": "div(a, b) raises ZeroDivisionError when b is 0.",
    "requirements": ["When b is 0, div(a, b) shall raise ZeroDivisionError."],
    "acceptance": ["Given b is 0, When div(1, b) runs, Then it raises ZeroDivisionError."]
  },
  "tasks": [{
    "id": "T-001",
    "title": "Reject a zero divisor",
    "discipline": "TDD",
    "requirements": ["When b is 0, div(a, b) shall raise ZeroDivisionError."],
    "checklist": ["Write a failing test for b = 0", "Make the test pass"],
    "depends": [],
    "files": ["calc.py", "test_calc.py"]
  }]
}'
```

The CLI returns `next_action` and a ready-to-send `next_request` for every step, so an agent can follow the loop without guessing the schema.

## Commands

| Command | Purpose |
| --- | --- |
| `classify` | Route signals to SDD/ODD and a unit to TDD, EDD, verify-only or split. |
| `init` | Create a plan with spec, requirements, acceptance and optional tasks. |
| `orchestrate` | Register, track, requeue, hand off or take over coordination. |
| `next` | Claim a runnable task and receive its brief, route and completion template. |
| `complete` | Record checklist, evidence, integration and finish a task. |
| `check` | Mark one checklist item. |
| `drift` | Change scope, requirements, design or a task; discards stale evidence. |
| `revise` | Patch task context/verify, acknowledge dependents, add/replace tasks. |
| `approve` | Record user approval for requirements, design or drift (gated SDD). |
| `task-status` | Block or release a claim with a reason. |
| `note` | Record facts, invariants, gotchas or decisions for later briefs. |
| `prepare-edd` | Save an EDD baseline before sampled-output work. |
| `resume` / `progress` / `spec` | Read open plans, progress, or approved sections. |
| `finalize` | Close a gated SDD plan with acceptance evidence. |
| `commands` | Print the full machine-readable command catalog. |

All commands accept one JSON object and return one JSON object; errors include a `next_request` or `commands` recovery.

## Plan lifecycle

1. **Plan** — classify signals, write requirements and acceptance, choose SDD/ODD, route each task discipline.
2. **Approve** — hard-signal SDD waits for explicit user approval of requirements, then design.
3. **Execute** — coordinator claims tasks inline or launches delegated workers; workers follow their brief, preserve invariants and send completion evidence.
4. **Drift** — if scope changes, `drift` updates the task, reopens its evidence revision, and names dependent checks; nothing stale stays done by accident.
5. **Close** — ungated plans complete after the last task; gated SDD plans verify acceptance and `finalize` with evidence.

## Skill and references

`SKILL.md` is the agent-facing entry point. Detailed protocols live next to it:

- [references/sdd.md](references/sdd.md) — requirements, design approval, drift and gated validation
- [references/odd.md](references/odd.md) — exploration waves, probes, convergence and escalation
- [references/execute.md](references/execute.md) — coordinator loop, claims, launches, recovery and finalize
- [references/delegation.md](references/delegation.md) — model tiers, routing, fallbacks and ultra budget
- [references/tdd.md](references/tdd.md) — red/green/refactor evidence schema
- [references/edd.md](references/edd.md) — baseline, threshold and eval runs

The JSON schemas for plans and model maps are in `schema/`.

## Repository layout

```text
SKILL.md              agent entry point and rules
references/           SDD, ODD, execution, delegation, TDD, EDD protocols
schema/               plan and model-map JSON schemas
scripts/plan.py       CLI entry point (stdlib only)
scripts/qp/           planner, store, gates, routing, claims, execution
scripts/test_*.py     251 unit tests
```

## Development

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
```

The suite covers classification, schema validation, plan lifecycle, SDD gates, drift, EDD/TDD evidence, delegation routing, Windows/Posix storage behavior and guidance documentation consistency.

## License

MIT — see [LICENSE](LICENSE).
