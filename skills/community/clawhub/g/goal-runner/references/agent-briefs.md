# Sub-agent briefs

What each sub-agent prompt carries and what comes back. Every brief opens with the purpose line ("this task needs `___` so that `___`") and the task text verbatim, because a paraphrase drops acceptance criteria. Leave out summaries of earlier tasks: an agent needs its task, the interfaces it touches and the constraints.

## Scout brief (read-only; 0–3 in parallel)

- One question per scout, specific enough to answer: "which files implement X and where would Y wire in?", "what pattern do siblings use for Z?", "what would break if W changed?".
- Every finding cites `file:line`. A claim about code the scout has not opened is labeled a hypothesis.
- Report: cited findings, then what was looked for and not found (with the search used), then open hypotheses. No edits.

## Coder brief (one per task; sole writer)

Include the scout findings verbatim and the project's global constraints, plus these rules:

- Follow existing patterns and cite the instance (`file:line`), or state "no precedent found" and choose what is cheapest to reverse.
- New or changed behavior gets its test first where a seam exists: see it fail for the right reason, quote that, then write the minimum that turns it green.
- When a command fails, read the full error, change the one thing it names, and retry once. After a second failure on the same step, stop and report.
- Log each assumption with its choice, reason and blast radius.
- Scope is the task exactly. Adjacent problems are reported, not fixed.
- Don't commit, push, branch, or edit the roadmap file; the coordinator owns those. Don't spawn sub-agents, reviewers included: review comes from the coordinator.

The full report goes to the report file in exactly this template, which the coordinator checks with `scripts/check-run.mjs report`. The reply to the coordinator is only the status line, file list, one-line test summary and concerns.

```markdown
## Status
DONE | DONE_WITH_CONCERNS: <concerns> | NEEDS_CONTEXT: <question> | BLOCKED: <reason>
## What changed
- `<path from the repo root>` — <why>
## Verification
- `<command>` → `<quoted output>` — verified | assumed (<what breaks if wrong>) | not run: <why>
## Assumptions
| Question | Choice | Why (file:line or "no precedent found") | Blast radius if wrong |
|---|---|---|---|
## Found along the way
- <adjacent problem, or "none">
```

List every file changed and nothing else. A `verified` line quotes the output seen. An empty section says `none`. When a report check fails, fix the listed problems in the report only; output not observed becomes `not run`.

| Status | Meaning | Coordinator's response |
|---|---|---|
| `DONE` | every acceptance criterion observed green | continue to the report check |
| `DONE_WITH_CONCERNS` | complete, but correctness or scope is in doubt | settle those concerns before review; pass other observations to the reviewer |
| `NEEDS_CONTEXT` | one specific piece of information is missing | supply it and re-dispatch on the same model |
| `BLOCKED` | cannot complete | missing context → supply it; reasoning problem → stronger model; too large → split; task text wrong → rule on the correction, ledger it, re-dispatch with the ruling. Don't resend the same brief to the same model unchanged |

## Reviewer brief (1, or 2–3 lenses in parallel)

- The diff as a file, and one lens per agent when split: correctness / design / tests.
- The roadmap's global constraints, verbatim, with exact values and formats. Don't add "do not flag X" or "treat Y as minor".
- Read the whole function or file before judging a hunk, and cite `file:line`.
- A `blocker` names a concrete failure in one sentence ("user does X → wrong Y"); without one it is a `suggestion`. Zero findings is a valid outcome.
- Check that every acceptance criterion is in the diff, and name deviations. A requirement that lives in unchanged code or spans tasks is reported as `⚠️ cannot verify from diff`. If the task text itself is the problem, say so.
- Read-only: no edits, no sub-agents, and only `git show`, `git diff` and `git log`.

## Fixer brief (0–1; only after blockers)

The coder brief plus the blocker findings verbatim and "Fix exactly these findings — nothing else." It uses the same report format. Extra improvements are out of scope and get stripped or sent back.
