---
name: coding-tactics
description: >-
  Tactical coding methodology selector and executor. Auto-selects the appropriate development
  method (TDD / BDD / API-First / Security-First / Direct Implementation) based on task context,
  or use the specified method directly. Use when a user requests a method, scenario-standards
  reaches implementation, or the task context implies one. Supports direct invocation:
  `/coding-tactics tdd`, `/coding-tactics bdd`, etc.
allowed-tools: Read, Edit, Bash, Glob, Grep, WebFetch
metadata:
  author: shipmate
  version: "1.2.1"
  openclaw:
    emoji: "⚡"
    requires:
      bins:
        - python3
---

# coding-tactics

Select one development method, load its reference file, and follow its checkpoints without mixing rules from other methods.

## Method Selection

| Context | Method | Load |
|---|---|---|
| Clear I/O business logic; "test first", "TDD", "测试先行" | **TDD** | `references/tdd.md` |
| Unclear user story / behavior; "BDD", "行为驱动" | **BDD** | `references/bdd.md` |
| Multi-team / frontend-backend parallel; "API first", "先定义接口" | **API-First** | `references/api-first.md` |
| Auth / payment / sensitive data; "security", "安全", "鉴权" | **Security-First** | `references/security-first.md` |
| Simple CRUD / prototype / trivial change | **Direct** | `references/direct-implementation.md` |

Explicit command (`/coding-tactics <method>`) loads that file directly.

- **Standalone**: State the recommended method, 1–2 line rationale, and what to expect; wait for confirmation unless already authorized.
- **Internal routing** (`workflow-orchestrator` / `scenario-standards`): Select and proceed without re-confirming; return `status`, `method`, and non-empty `checkpoints` when structured handoff is required.

`execution_profile` and `method` are independent (TDD can be light; Direct can be strict).

## Execution Rules

1. Follow the loaded method file's checkpoints in order; show real command output at each checkpoint.
2. Never mix rules across methods. If a method file is missing, fall back to `references/direct-implementation.md` and tell the user.
3. If the task turns out to need a different method, stop, note the last completed checkpoint, explain why, and ask whether to restart from the beginning or continue under the new method.
4. When invoked from `scenario-standards`, return to the scenario flow after completing the method.

## Recording

Uses `scripts/shipmate_record.py` (joins `SHIPMATE_WORK_ITEM`/`--wi` or standalone log; exit 4 if data dir unwritable—report, do not redirect `XDG_DATA_HOME`).

```bash
python3 scripts/shipmate_record.py note method --data '{"method":"tdd","checkpoints":["red","green","refactor"],"selected_by":"auto"}'
python3 scripts/shipmate_record.py run --expect fail -- <test command>   # red
python3 scripts/shipmate_record.py run --expect pass -- <test command>   # green
python3 scripts/shipmate_record.py derive tdd
```

`run` preserves the command's exit code (so a met `--expect fail` still exits non-zero). Use `--step verify` when the run is the work item's verification. `note method` is the `coding-tactics` handoff in a strict workflow (in light/standard, `wf.py decide --method` suffices and `derive tdd` falls back to it).
