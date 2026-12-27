---
name: goal-runner
description: >-
  Autonomous multi-task orchestration loop over a roadmap file (ROADMAP.md, TODO.md, or any checkbox task list) - pairs with the built-in /goal Stop hook to work tasks ONE at a time until the file is done, with sub-agents doing the work and a box ticked only on observed evidence. No commits or pushes unless the goal text explicitly authorizes them. Blocked tasks are annotated and skipped, never faked. Use this skill whenever the user says "work on the roadmap tasks til completion", "work the roadmap until completion", "work on tasks until completion using sub agents", "launch sub agents to work the tasks", "/goal-runner", or sets a /goal naming a roadmap/task file - even if they don't name the skill. Not for a single defined task (use autopilot or task-executor) and not for interval-scheduled reruns (use loop).
---

# Goal Runner

Works a task file top to bottom, one task at a time, until nothing unchecked remains. Sub-agents write and review the code; the main agent coordinates and closes each task on observed evidence. The built-in `/goal` command adds a Stop hook that keeps the session going until the condition holds; the loop also works without it.

## The contract

1. **The main agent never codes**, not even a two-line fix or a reviewer's one-line finding. Its own edits are limited to the roadmap file and the run folder. Every code change then passes the same review and regression gates, and the coordinator's context stays free for the whole run.
2. **One task in flight, one writer to the tree.** Scouts and review lenses can run in parallel inside a task, but two writers or two concurrent tasks make a red suite impossible to attribute.
3. **No commits or pushes by default.** Only goal text that names them ("commit each task", "commit and push to <branch>") authorizes them; silence is a no. Without it, leave the tree uncommitted and end the report with a ready-to-paste commit block.
4. **When commits are authorized,** make one commit per verified task, right after its gates pass, and never while the suite has new failures. Push only if the goal text names that too, and never force-push. Starting on the default branch with no branch named, create one and log it as an assumption.
5. **Tick a box only with the evidence in hand** (the close-out step). A result you did not observe is `not run`, never `passed`.
6. **Don't pause for preferences.** Log an assumption with its blast radius and continue. The one permitted question is which task file to use, in Phase 0.

## Coordinating

**Scale agents to blast radius,** not task length. A wording fix gets one coder and one reviewer. A task touching auth, money, migrations, or 3+ layers gets the full set:

| Role | Count | Parallel? | Model chain | When |
| --- | --- | --- | --- | --- |
| Scout (read-only) | 0–3 | with each other | `scout` | the task touches more than 2 files or an unfamiliar layer; one question per scout |
| Coder | exactly 1 | never | `coder`; `coder_high_risk` for the blast-radius cases above | every task |
| Reviewer | 1, or 2–3 lenses | with each other | `reviewer` | lenses (correctness / design / tests) when the diff is large or touches auth, data or money |
| Fixer | 0–1 | no | `fixer`; second cycle → top of `coder_high_risk` | review found blockers |

The first scout question is the one whose answer could invalidate the approach.

**Sub-agent reports are testimony.** Quoted output or a `file:line` makes a claim evidence. When two agents disagree, open the file or run the command yourself.

**Hand artifacts over as files.** Everything lives in `.claude/goal-runner/<run>/`, where `<run>` is the task file's name, lower-cased, without its extension (`roadmap` for `ROADMAP.md`), so a resumed session finds it. Write each brief to `task-N-brief.md`. The coder writes its report to `task-N-report.md` and returns only its status line, file list, one-line test summary and concerns. Reviewers get the diff as `task-N-diff.patch`. Text pasted into a prompt or printed back stays in the coordinator's context for the rest of the run.

**Keep the ledger.** `progress.md` in the run folder is what survives compaction. Append one line per step, in these exact words, because a script reads them:

- `Task N: started (BASE <sha7>)`
- `Task N: coded (<status line>)`
- `Task N: report check PASS` or `Task N: report check FAIL (<n> problems)`
- `Task N: reviewed (<n> blockers)`
- `Task N: fix round R/2 (<open findings>)`
- `Task N: regression (<summary line>)`
- `Task N: complete (<evidence one-liner>[, commit <sha7>])`
- `Task N: BLOCKED (<reason>)`
- `Ruling: <what you decided> — <why> — <cost if wrong>`

After compaction or a `handoff` resume, run `node <skill dir>/scripts/check-run.mjs next .claude/goal-runner/<run>/progress.md` (`<skill dir>` is the folder this SKILL.md was loaded from) and continue at the step it prints. Trust the ledger and `git log` over recollection: a step with its line is not run again, and a task with a `complete` line is done.

**Judge findings yourself.** Reviewer briefs never say what to ignore or rate as minor. Let the finding come back, weigh it with the cross-task context the reviewer lacks, and record the decision as a `Ruling:`. Don't drop one silently.

Compose sub-agent prompts from [references/agent-briefs.md](references/agent-briefs.md).

## Model routing

`~/.claude/model-inventory.json` (written by `model-inventory`, when installed) maps roles to fallback chains. Resolve it once in Phase 0 and pass each spawn's model explicitly. Routing never blocks the run or marks a task BLOCKED; every failure below falls back to no override, with a one-line note.

1. **Trust gate.** Use the file only if it parses, `probed` is true, and `generated_at` is under 7 days old. If it fails and `model-inventory` is installed, run that skill once in Phase 0. If the skill is absent or discovery fails, note "run /model-inventory to re-enable routing".
2. **Sanity check.** If that skill's `scripts/scan.sh` is available, run it; it spends no tokens. Drop a cached CLI whose binary or auth signal has vanished. Don't probe models after kickoff, and don't edit the inventory file.
3. **Resolution.** Take the chain's first entry not marked `unavailable`, `blocked-by-auth` or `quota-exhausted`. Pass only bare aliases (`haiku`/`sonnet`/`opus`/`fable`) as the Agent tool's `model` and skip anything else. `bash_workers` entries are not spawn targets.
4. **Rejected spawn.** Use the next chain entry, then no override, and log it.
5. **Goal text wins.** "Use opus for everything" overrides every chain.

## Workflow

### Phase 0 — Setup (once)

1. **Find the task file:** the one named in the goal text, else `ROADMAP.md`, `roadmap.md` or `TODO.md` in the repo root. If there are several or none, ask once.
2. **Parse the tasks.** `- [ ]` lines are the queue, in file order. If the file is prose, rewrite it into checkbox form and show the parsed list in the kickoff message. If nothing is unchecked, report "roadmap already complete" and stop.
3. **Baseline the suite** and quote its summary line. Failures that already exist belong to the baseline.
4. **State the git posture** in the kickoff message. If commits are authorized, read `git log --oneline -5` and follow the project's message convention.
5. **Resolve models** and state the result per role, or "no inventory — session model throughout".
6. **Open the ledger** (first line names the task file), or resume one that names the same file. Before the first commit, keep the folder out of git: `git check-ignore -q .claude/goal-runner || echo '.claude/goal-runner/' >> .git/info/exclude`.
7. **Look for conflicts in the queue:** tasks that touch the same file or interface, a task that consumes a name, signature or path an earlier one produces differently, and tasks that contradict a global-constraints block. Record each pair checked and its verdict in the ledger, and rule on every conflict before task 1.

### Per-task loop

1. **State the purpose:** "this task needs `___` so that `___`". If the roadmap and nearby docs don't supply the second half, take the cheapest-to-reverse reading and log it, or mark the task BLOCKED if every reading is expensive to undo.
2. **Scout** when the table calls for it, and pass the findings to the coder verbatim.
3. **Code.** Record `BASE` (`git rev-parse HEAD`) in the ledger and snapshot the tree with `node <skill dir>/scripts/check-run.mjs snapshot .claude/goal-runner/<run>/task-N-before.json`, which keeps this task's changes separable from earlier uncommitted ones. Spawn one coder with the coder brief. It never commits and never touches the roadmap file.
4. **Report check — at most two corrections.** Run `node <skill dir>/scripts/check-run.mjs report .claude/goal-runner/<run>/task-N-report.md --since .claude/goal-runner/<run>/task-N-before.json`. It checks the template and status line, that `verified` lines quote output, that `DONE` has no unverified line, that What changed matches exactly the files this task changed, and that HEAD did not move. On `report-check: FAIL`, send the problem lines to the same coder (or a fresh agent with only the report, the problem lines and the diff): "Do not redo the work. Fix only these problems in the report. Output you did not observe becomes `not run`; never write output you did not see." A third FAIL makes the task BLOCKED (`report failed its check after two corrections`). A fixer's report goes through the same check.
5. **Review** this task's changes with `code-review` if installed, otherwise with the reviewer brief. Nothing is committed yet, so the diff is `git diff <BASE> -- <files from the checked report>` plus any new files in full. If an earlier uncommitted task touched the same file, say so in the brief. Resolve the reviewer's `⚠️ cannot verify from diff` items yourself; a confirmed gap counts as a blocker. Blockers go to a fixer and are re-reviewed, for at most two cycles; survivors make the task BLOCKED. Suggestions are logged, not applied.
6. **Regression.** Run the full relevant suite and quote the summary line. If the diff renames a symbol, changes a default or signature, or touches shared state, also run `regression-hunt` if installed; a `confirmed` regression is a blocker. The gate is no new failures against the Phase 0 baseline.
7. **Close out** when all four are observed: the last report check printed `report-check: PASS`, review has zero blockers, the regression gate passed, and the task's own behavior was verified with quoted output. Tick the box, then commit and push only as authorized.
8. **Blocked** (destructive step, missing access, spec contradicts the codebase, two failed fix cycles, or a report that failed its check): annotate the line as `- [ ] <task> — BLOCKED: <one-line reason>`, leave it unchecked and unreworded, and go to the next task.

### Completion

The goal holds when every box is ticked and the last suite run is quoted green (or matches the baseline). If blocked tasks remain, it does not hold; never tick a blocked box to satisfy the Stop hook.

The final report leads with that outcome, then gives each task with its evidence and commit hash if any, blocked tasks with the one decision each needs, logged assumptions and suggestions, and every `Ruling:` line in order with its cost if wrong, since this is the only place the user sees decisions made for them. Without commit authority, it ends with the commit block.

If context runs low mid-roadmap, use `handoff` if installed, recording queue position, baseline, branch and per-task status. Otherwise the ledger is enough to resume from.
