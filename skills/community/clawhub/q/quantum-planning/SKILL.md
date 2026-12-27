---
name: quantum-planning
description: Plan implementation with SDD or Organic Driven Development, route deterministic tasks to TDD and model behavior to evals, and resume evidence-backed execution. Use it for a scoped implementation plan or handoff.
---

# Quantum Planning

Invoke with `/quantum-planning` in clients with slash skills or custom commands. In Codex, select it with `$quantum-planning`.

## Start

1. Inspect current behavior and project instructions in the repository. Establish the outcome, scope, non-goals, components, assumptions, risks, acceptance, verification, rollback, and handoff. Label evidence and assumptions separately. Use Mermaid when dependencies or flows need a diagram.
2. For substantive work, load `grill-me` when available. Skip it when you run as a delegated or non-interactive agent: choose the reversible default for each open decision and record it as an assumption. Resolve one blocking decision at a time with a recommended answer. Use repository evidence for discoverable answers and choose reversible defaults for the rest. Keep the planning session read-only in the project.
3. From this skill's directory (for example `~/.agents/skills/quantum-planning` after a global install), run `python3 scripts/plan.py resume --json '{}'` from the project. When the skill lives elsewhere or `HOME` is overridden, run that `scripts/plan.py` by its absolute path. On Windows, use `py -3` when `python3` is missing, and send the JSON on stdin when the shell strips the quotes from `--json`. `selected` is set only when exactly one plan is `active`. `resume` lists only open plans; read a finished plan with `progress` with its `key`, which reports `phase: "complete"`. Otherwise read each plan's `state` (`active`, `awaiting_finalize`, `awaiting_approval`, `blocked`, `stale`) and `next_action`, and ask for the key when several fit. When `resume` lists no plan, choose a new key yourself: lowercase letters, digits, and hyphens, up to 64 characters, such as `safe-divide`. Use the key in every subsequent request.
4. Choose the strategy, explain why in one sentence, and open its reference. For planning, stop at a handoff or approval. When asked to execute or continue implementation, assign one coordinator and follow [Execute a plan](references/execute.md).

## Route planning

Call `classify` with a `signals` object of named signal lists, such as `{"signals": {"hard": ["public-contract"], "soft": []}}`. For a local, reversible change put `"trivial": true` inside `signals`, as in `{"signals": {"hard": [], "soft": [], "trivial": true}}`; at the top level it is an unknown field. `init` takes the same `signals` object.

| Condition | Result |
| --- | --- |
| Any hard signal | SDD with requirements and design approval |
| At least three distinct soft signals | SDD with one handoff for approval |
| Local, reversible, trivial change with no signals | Micro-plan in chat |
| Other substantive work | ODD |

Hard signals are `public-contract`, `migration`, `security-or-payments`, `irreversible`, and `requested-spec`. Soft signals are `three-modules`, `multiple-phases`, `external-failures`, `external-acceptance`, and `unclear-outcome`. Count separate modules and phases, and count unclear outcomes when stakeholders disagree on what to deliver. Uncertainty about how to deliver fits ODD in the absence of an SDD threshold. An explicit spec request still creates a spec for a small change.

- [SDD](references/sdd.md) defines requirements, design, tasks, approvals, and drift.
- [ODD](references/odd.md) defines exploration waves, convergence, and escalation.

## Route each task

Call `classify` with `unit`, an object of three booleans: `disposable_spike`, `model_output`, and `deterministic_change`. For example `{"unit": {"deterministic_change": true}}` returns `{"discipline": "TDD"}`, and a unit with both `model_output` and `deterministic_change` returns `split`. A disposable exploration probe uses `verify-only`. Model or agent behavior that depends on sampled output uses [EDD](references/edd.md). A changed, publicly observable deterministic behavior uses [TDD](references/tdd.md). Documentation, visual changes, configuration, and declarative infrastructure use `verify-only` unless the task changes verifiable application behavior. Split mixed model behavior and deterministic parsing, validation, or tool wrappers into distinct tasks.

Each task carries an ID such as `T-001`, a title, a discipline (`TDD`, `EDD`, or `verify-only`, in any letter case), EARS requirements, a required checklist, dependencies, and write paths relative to the project root. Write the checklist as strings, which become `C-1`, `C-2`, and so on in order, or as `{"id": "C-1", "text": "…"}` objects. Fill its `context` from your own exploration: `route` lists 1 to 8 `{"path","symbols","why"}` steps in reading order, and `skip` lists paths the worker should not open. When a suite is slow, add `verify: {"command": "…", "timeout_seconds": 900}` (at most 3600) so the worker sets its tool timeout. Workers receive both in the `brief` from `next`. Add them to an existing task with `revise` and `patch_tasks: [{"id": "T-001", "context": {…}, "verify": {…}}]`. Keep each task independently verifiable and within one pull request. Group work by module: more than 20 pending tasks returns a `warnings` entry. Use [Delegation](references/delegation.md) only when it adds capacity or an independent check.

Write each requirement in one EARS pattern. The subject names the system or component, such as `the system`, `div(a, b)` or `el módulo de pagos`, and needs a letter. The response after `shall` states concrete behavior in at least two words. A placeholder such as `TODO`, `TBD`, `FIXME`, `___` or `<response>` counts as no word in any letter case; a marker the requirement is about goes in matching quotes, such as `"TODO"`.

- Ubiquitous: `<subject> shall <response>.`, such as "The parser shall reject empty input."
- Event: `When <trigger>, <subject> shall <response>.`, such as "When b is 0, div(a, b) shall raise ZeroDivisionError."
- State: `While <state>, <subject> shall <response>.`
- Optional feature: `Where <feature>, <subject> shall <response>.`
- Unwanted behavior: `If <condition>, then <subject> shall <response>.`

## Use the CLI

Run the command from the project. Pass one JSON object with `--json`, even `'{}'`; without it the CLI reads stdin and waits for it to close. Read the JSON result. Commands that act on a plan accept an optional `key`, `storage`, and `expected_revision`: the plan `revision` your request is based on, refused with `stale_revision` once the plan moved on. `init` requires `key` and takes neither `storage` nor `expected_revision`. `commands` lists each command's required and optional fields. A missing field fails with `invalid_request` and names it in `missing`, including the fields an `orchestrate` or `delegate` `action` needs. Every result about one plan, `init` and each `resume` entry included, names `next_action` and a `next_request` to send for it, with null for each value you supply. An unknown field or value fails the same way and lists the accepted ones in `allowed`. Every error carries `commands` or `next_request` to send next, or `stop` with its `reason`; input that is not JSON fails with `invalid_json`, a `hint` showing a valid object, and `next_request` for `commands`. A field of the wrong JSON type fails with `invalid_request`, names the field in `field` as a dotted path such as `spec.acceptance` or `tasks[0].checklist`, lists the accepted kinds in `expected`, names the kind sent in `found`, and adds a `hint`; that includes an explicit `null` at any depth, so leave an optional field out instead of sending null.

Approvals belong to the user. A result whose `next_action` is `approve_requirements`, `approve_design`, `approve_drift`, or `escalate` carries `user_gate`. Send that request only when the user approved it or your brief explicitly authorizes approvals; otherwise stop and report the pending gate. Status names an approval only once no claim runs, and `approve` fails with `wrong_phase` before then: finish or await the running claims first, as `next_action` says. An ODD or ungated SDD plan closes when its last task is done, with `next_action: complete`; only a gated SDD plan stops at `finalize`.

```sh
python3 scripts/plan.py progress --json '{"key":"sample"}'
```

With no hard signal, fewer than three soft signals, and no `trivial`, `init` creates an ODD plan, and a plan created with tasks is ready for execution. Before the first `next`, register the coordinator with `orchestrate`, `action: "start"`, and a `coordinator` ID: `init` names that request as its `next_request` ([Execute a plan](references/execute.md), step 1). [SDD](references/sdd.md) describes the other shapes. This request runs as written:

```sh
python3 scripts/plan.py init --json '{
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
    "files": ["calc.py", "test_calc.py"],
    "context": {"route": [{"path": "calc.py", "symbols": ["div"], "why": "Function to change"}], "skip": []},
    "verify": {"command": "python3 -m unittest test_calc", "timeout_seconds": 300}
  }]
}'
```

A plan with two tasks, where the second runs after the first, lists the first in the second's `depends`. This request also runs as written, under another key:

```sh
python3 scripts/plan.py init --json '{
  "key": "stats-fns",
  "title": "Add mean and median",
  "signals": {"hard": [], "soft": []},
  "spec": {
    "outcome": "stats.py offers mean and median.",
    "requirements": ["The mean function shall return the arithmetic mean of a list.", "The median function shall return the middle value of a sorted list."],
    "acceptance": ["Given [1, 2, 3], When mean runs, Then it returns 2.", "Given [3, 1, 2], When median runs, Then it returns 2."]
  },
  "tasks": [
    {"id": "T-001", "title": "Add mean", "discipline": "TDD",
     "requirements": ["The mean function shall return the arithmetic mean of a list."],
     "checklist": ["Write a failing test for mean", "Make the test pass"], "depends": [],
     "files": ["stats.py", "test_stats.py"]},
    {"id": "T-002", "title": "Add median", "discipline": "TDD",
     "requirements": ["The median function shall return the middle value of a sorted list."],
     "checklist": ["Write a failing test for median", "Make the test pass"], "depends": ["T-001"],
     "files": ["stats.py", "test_stats.py"]}
  ]
}'
```

Write paths are relative to the project; a trailing slash or a leading `./` is dropped, so `evals/` is stored as `evals`.

To change a task after `init`, send `drift`, never a `drift` field on `revise`. It works on a pending, claimed, or done task and carries the change: `spec` (`requirements`, `acceptance`, `design`), `task` (`requirements`, `checklist`, `title`, `files`, `context`, `verify`), and any new `hard` signals. This request runs as written after the `init` above:

```sh
python3 scripts/plan.py drift --json '{
  "key": "safe-divide",
  "task_id": "T-001",
  "reason": "Callers also divide by a float zero.",
  "spec": {
    "requirements": ["When b is 0 or 0.0, div(a, b) shall raise ZeroDivisionError."],
    "acceptance": ["Given b is 0.0, When div(1, b) runs, Then it raises ZeroDivisionError."]
  },
  "task": {
    "requirements": ["When b is 0 or 0.0, div(a, b) shall raise ZeroDivisionError."],
    "checklist": ["Write a failing test for b = 0.0", "Make the test pass"]
  }
}'
```

A list you send in `spec`, such as `spec.requirements`, replaces the whole stored list, in `drift` and `revise` alike: send every requirement that still applies. A claimed task also needs its holder's `worker`; a delegated claim needs `coordinator` and `stopped: true` once its worker stopped. The drift ends the claim, drops an EDD baseline, and a done task loses its evidence. Every drift raises the task's evidence `revision` by one, a pending task's included, and its evidence templates carry `"revision"`: `complete` refuses evidence without the current revision, or the very evidence a drift discarded, with `stale_evidence`, whose `commands` hold the fresh template. The brief says which case applies: `reopened` for a task that was done before the drift, which may record `already_met` ([TDD](references/tdd.md)), or `revised` for any other task, which records a normal red run. A done or running dependent stays as it is; the result lists `dependents` and names them in `hint`, and every later result repeats them in `dependent_checks` until each one is drifted or acknowledged: drift each one the change breaks, and send `revise` with `acknowledge`, the list of checked task IDs, and `reason` for each one that still holds. A `revise` that changes approved requirements lists every done task in `dependent_checks` the same way. While any remain, `next_action` is `check_dependents`, whose `next_request` is that `revise`, and `finalize` fails with `dependent_checks_open`. A drift that removes a spec requirement another task still lists returns `warnings` naming that task. A drift also keeps a digest of the EDD baseline it drops, on a done or a claimed task: `prepare-edd` refuses the same baseline again with `invalid_evidence`, so measure it anew. On a plan without hard signals the task is pending again at once. On a gated plan, or with new `hard` signals, each result names the next gate in `next_request`: changed requirements, then design, then `approve` with `phase: "drift"`. [SDD](references/sdd.md) describes the gates.

| Command | Required | Use |
| --- | --- | --- |
| `classify` | none | `signals` returns the strategy; `unit` returns the discipline, as above |
| `resume` | none | Open plans with `state` and `next_action` |
| `progress` | none | Counts, `blocked_ids`, and `next_action` |
| `spec` | `section` | Read `requirements`, `design`, or `acceptance` with the plan `revision` |
| `orchestrate` | none | Status by default. `start`, `track`, and `requeue` also need `coordinator`; `track` also needs `task_id`, `launch_id`, and `run_id`, and reads `worker` from the claim |
| `next` | none | Claim and brief. Send `coordinator` once one is registered. With `delegated`, `task_id`, `coordinator`, and `capabilities` (required for a new delegated claim) it also mints `worker`, routes on `models.json` or on defaults from `capabilities`, and returns `route`, `dispatch`, and `launch_id`. A second claim beside a running one needs `parallel: true`; a `busy` result names that request |
| `complete` | `evidence`, `task_id`, `worker` | Mark `checked` and finish. Send `brief.commands.complete` with every null filled; a delegated one carries its `launch_id` |
| `prepare-edd` | `baseline`, `task_id`, `worker` | Save the EDD baseline before work: `"baseline": {"dataset": "…", "graders": "…", "baseline": 0.4, "threshold": 0.8, "runs": 2}`. Send `brief.commands.prepare_edd` |
| `note` | `kind`, `paths`, `task_id`, `text` | Record a finding. Send `brief.commands.note`; it also works on a done task while the plan is open, from that task's last `worker` or with `coordinator`; any other `worker` fails with `not_claimed`. A complete plan is read-only: start a new plan with `init` |
| `drift` | `reason`, `task_id` | Change a task's spec, requirements, or checklist in any state, as above |
| `delegate` | none | `action: "launch-failed"` with the failed `launch_id` defers a model and returns the next `route` |
| `task-status` | `status`, `task_id`, `worker` | Block or release a claim with `reason` |
| `revise` | none | Change spec or tasks. `patch_tasks` sets `context` or `verify`; `acknowledge` with `reason`, sent alone, clears listed `dependent_checks`; it fails with `wrong_phase` until changed requirements are approved, and with `busy` while a drifted task the check names is being redone. While a claim runs it fails with `busy`, except `tasks` alone with `reason` whose `files` are disjoint from every running claim. A malformed `revise` fails with `invalid_request` and a `next_request` that is the same `revise` with the refused value set to null. In `validation` without corrective `tasks` it fails with `wrong_phase` and `commands.drift` and `commands.revise`, never `finalize` |
| `finalize` | `evidence` | Close only a gated SDD plan, after acceptance and when `next_action` is `finalize`: send its `next_request`, `"evidence": {"commands": [{"command": "…", "exit_code": 0, "result": "…"}], "revision": 2}`. After a drift, put the evidence `revision` inside `evidence`, as shown, not at the top level |
| `approve` | `phase` | Record explicit user approval |
| `commands` | none | Every command with its fields |

The CLI owns state and publishes generated `spec.md` and task Markdown for the user. For ordinary work, query `resume`, `progress`, or `next`. Use `render` to refresh generated views after a reported publication failure. Apply revisions through the CLI and record why. Plan files live under `~/.local/state/plans`. On initial creation only, an unavailable persistent store may use the private temporary store reported as `tmp-fallback`. Plans without activity for 30 days expire; `init` on an expired plan's key returns `next_request` `gc`, which frees the key. The response includes the storage location so the handoff can identify temporary plans.
