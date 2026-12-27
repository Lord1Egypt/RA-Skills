# Team Collaboration, Native vs. Controlled Orchestration & Model Tiering

Practical engineering patterns for choosing the right level of autonomy, coordinating multi-worker changes cleanly, and calibrating briefs across model tiers.

---

## 1. Execution Spectrum: Direct -> Single Subagent -> Native Lead -> Controlled Team

Every extra agent adds context-boot tokens and coordination overhead. Pick the lightest mode that genuinely pays for itself:

| Mode | Command Surface | Best Fit | Trade-Off |
|---|---|---|---|
| **Direct** | No subagent | Quick lookups, 1–3 file edits, tightly coupled sequential work | Zero coordination tax; shares your context |
| **Single Subagent** | `claude-subagent -C <repo> "..."` | Context compression (`--readonly`), noisy test-fix loops, one isolated feature (`-w`) | Clean context & resumable `#1`, single track |
| **Native Claude Lead** | `claude-subagent -C <repo> --agents <json> "..."` | Multi-part goal where one Claude Code Lead dynamically decomposes & runs internal `Task` / `SendMessage` / `EnterWorktree` / `Workflow` workers | Lowest orchestrator friction (1 command, live nested progress via auto `--forward-subagent-text`), but single provider/route and internal merge control |
| **Controlled Multi-Session Team** | `claude-subagent team init/spawn/wait/check/close` | Parallel workstreams needing mixed models/providers, explicit `--owns` / `--protect` file boundaries, a shared board (`board`/`post`), and coordinator-gated serial merges | Full external visibility & contract enforcement across independent `#1`, `#2` sessions |

### Interoperating With Native Claude Code Background Sessions
- `claude-subagent ps --native` queries native `claude agents --json` alongside workspace subagent sessions so you can see running interactive or `claude --bg` sessions before spawning duplicate work.
- Claude Code's experimental interactive Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, `tmux`/split-pane teammates) require an interactive terminal session and do not spawn extra teammate tools inside `-p` print mode. In headless `-p`, native `Task`, `ListAgents`, `SendMessage`, `EnterWorktree`/`ExitWorktree`, `Workflow`, and `--agents` already work out of the box.

---

## 2. Team Collaboration Principles

What makes parallel agents actually ship clean code is rarely the spawner—it is **context architecture and the integration contract**:

1. **Subagents are for context control & orthogonal work, not org charts**:
   - Resist modeling human corporate hierarchies ("CEO -> PM -> dev -> QA") where agents burn tokens writing alignment memos. Split work only when context isolation, breadth-first exploration, or genuinely disjoint code slices pay back the coordination overhead.
2. **Artifact-based handoffs & single-writer shared surfaces**:
   - Summarizing nuanced decisions through chat handoffs is lossy—parallel workers acting on vague summaries make conflicting implicit design choices ("code fighting itself"). When multiple workers share types, APIs, or invariants, anchor the contract in a concrete file or spec on disk so everyone reads the same ground truth.
   - Assign disjoint directories or files per writer (`--owns src/auth/,tests/test_auth.py -w wt-auth`), and keep shared surfaces coordinator-owned (`--protect pyproject.toml,package-lock.json,CHANGELOG.md,src/routes.py`). When a worker needs a protected-file change, it posts the requested edit to the board (`team post`) and stops.
3. **Closed-loop verification & no cascading false completions**:
   - Give every worker a deterministic way to verify its own work (tests, typechecks, linters) and ask for exact `file:line` references, diff stats, and exact command + exit status rather than reassuring prose.
   - Never unblock downstream work on an upstream worker's unverified claim—verify real diffs and test results first so one flawed slice doesn't poison dependent tasks.
4. **Serial rebase & verify integration**:
   - Run `claude-subagent team check <team> -C <repo>` before merging to catch ownership drift, protected-file edits (including renames), or cross-member overlaps, and read each member's actual `worktreeBranch` and `worktreePath` from `team status --json` (native Claude Code `-w <name>` typically creates branch `worktree-<name>`).
   - Integrate one worktree branch at a time, re-running combined tests after each merge so any regression points immediately to one slice instead of a three-way tangle.
5. **Independent adversarial review (countering conformity bias)**:
   - Same-model agents reviewing each other easily fall into false consensus when handed a reassuring summary. Give a fresh `--readonly` / `--role review` worker the requirement, diff, and concrete failure-mode questions—without the author's self-assessment—so it forms an independent verdict.
6. **Bounded concurrency & clean teardown**:
   - Keep active teams lean (typically 2–4 members; 3–5 max). Use `team wait` instead of manual polling loops, inspect member logs with `team logs <team> <member>`, inspect `git status --short`, and close teams (`team close --cleanup-worktrees`) once worktrees are integrated or ready to remove (`team close` refuses by default if any member worktree still has uncommitted edits).

---

## 3. Common Orchestration Patterns

### Pattern A — Native Claude Lead (Autonomous Single-Route Fan-Out)
Use when Claude Code itself should decide whether to handle a task inline or spin up internal specialists:
```bash
claude-subagent -C /repo \
  --agents '{"scout":{"description":"Read-only repo explorer","prompt":"Trace entrypoints and cite file:line."},"reviewer":{"description":"Independent bug reviewer","prompt":"Audit diffs for regressions and edge cases."}}' \
  "Goal: Fix token refresh race in src/auth/. Use scout if needed, implement with regression tests, and have reviewer audit the diff before finishing."
```
`--forward-subagent-text` activates automatically when `--agents` is passed in `stream-json` mode, so stderr shows `[subagent]` live progress while internal workers run.

### Pattern B — Controlled Parallel Worktrees + Serial Integration
Use when you want strict ownership checks, mixed models/providers, or coordinator-controlled merges:
```bash
claude-subagent team init v07-sprint -C /repo \
  --goal "Add rate limiting and update CLI docs" \
  --protect pyproject.toml,CHANGELOG.md

claude-subagent team spawn v07-sprint core \
  "Implement token-bucket limiter in src/ratelimit/ and pass pytest tests/test_ratelimit.py -q." \
  -C /repo -w wt-core --owns src/ratelimit/,tests/test_ratelimit.py --bg

claude-subagent team spawn v07-sprint docs \
  "Document rate-limit flags in docs/rate-limiting.md based on src/ratelimit/." \
  -C /repo -w wt-docs --owns docs/rate-limiting.md --bg

claude-subagent team wait v07-sprint -C /repo
claude-subagent team check v07-sprint -C /repo --json
claude-subagent team board v07-sprint -C /repo
```
If a member needs follow-up edits, resume its exact session & worktree with `claude-subagent team send v07-sprint core "Handle burst=0 cleanly and re-run pytest."`.

### Pattern C — Multi-Repo Fan-Out or Ongoing Role Rotation
- **Multi-repo**: Preflight `git remote -v` to separate user-owned repos from read-only third-party clones, then launch one plain native `claude-subagent -C <repo> "..."` per repo.
- **Ongoing sprints**: Rotate who writes vs. who reviews across releases (author never self-approves), keep handoff notes brief (`baseline SHA`, verified tests, open risks, next priority), and keep shared release files coordinator-owned.

---

## 4. Writing Effective Briefs & Inter-Agent Messages

Most multi-agent failures are specification, handoff, or verification failures—not model weakness. Keep prompts and peer messages clear, grounded, and free of ceremony:

### Initial Briefs (Spawn / Delegation)
- **Prevent the "telephone game."** When translating a user request into a worker brief, coordinators often paraphrase away critical negative constraints (*"don't break the legacy API"*, exact flags, IDs, or forbidden files). Pass user invariants, exact identifiers, and negative constraints verbatim—or point workers at a shared spec file on disk—instead of summarizing them loosely.
- **Self-contained by reference, not by copy-paste.** A fresh worker cannot see your parent conversation, so avoid implicit references (*"fix what we just discussed"*, *"handle the second case"*). State the concrete goal, relevant file paths/symbols, raw failing output or reproducer, and exact verification command—without dumping entire files the worker can read directly or padding prompts with persona fluff (*"you are a 10x architect"*).
- **Compression-on-ascent & disjoint scope for exploration.** Read-only scouts exist to absorb noisy exploration and return high-density signal. Specify a tight return format (e.g., concise table or bullets with `file:line`, no raw log dumps), give a rough effort bound so simple lookups don't sprawl, and partition parallel scouts into mutually exclusive angles/directories so they don't duplicate searches.
- **Explicit write boundaries & stop conditions.** State what paths belong to the worker (`--owns`), what shared files are off-limits (`--protect`), and when to stop and report back instead of improvising (e.g., if a protected file needs changing, requirements conflict, or the same verification error repeats twice). This prevents workers from editing lockfiles, weakening tests to make CI pass, or looping blindly.
- **Unanchored, adversarial reviews & investigations.** When delegating a review or root-cause hunt, pass the requirement, raw diff/symptom, and specific risk questions—not the author's diagnosis or *"I fixed X, please confirm"*. Leading conclusions trigger conformity bias.
- **Calibrate density to model capability:**
  - *Strong / frontier / reasoning models* (Opus, Sonnet, flagship reasoning): Give goal, non-obvious invariants, write scope, closed-loop verification command, and return shape—then get out of the way. Over-prescribing line-by-line edits wastes tokens and narrows reasoning.
  - *Weak / small / fast / local models* (Haiku, 7B–35B Ollama, cheap/free tiers): Shrink each call to one atomic change or extraction. Name exact target files and symbols, provide ordered steps, enforce strict output shape with `--json-schema` when needed, and set a clear stop condition.

### Follow-Ups, Intentional Compaction & Peer Messaging (`send`, `team send`, `team post`, `SendMessage`)
- **Send state deltas, not conversation theater.** Skip pleasantries (*"On it!"*, *"Looks good!"*) and long essay recaps on shared boards. Good peer messages are compact and actionable: `@recipient`, concrete `file:line`, changed interface or assumption, exact verification command + exit status, or one explicit blocker/question.
- **Quote raw evidence on follow-ups.** When resuming a worker (`send` / `team send`), include the exact failing output and `file:line` plus the specific delta needed—never vague *"it still fails, try again"* and never re-paste the whole initial brief.
- **Compact intentionally across phases (Research -> Plan -> Implement):**
  - Long threads accumulate context rot well before hitting token limits. Rather than endlessly lecturing a noisy or drifting session, distill verified findings/specs into a crisp artifact or brief and launch a fresh session.
  - Use `send` / `team send` for surgical follow-ups on the same slice where live worktree context helps; `fork` to branch an alternative design from a clean checkpoint; and a **fresh session** for phase transitions, unrelated tasks, independent reviews, or after context drift / tool degradation.
- **Verify real artifacts over fluent summaries.** Ask for exact commands, exit codes, and `file:line` references in replies, and verify disk/git state (`git status --short`, `git diff --stat`, `team check`) and key checks yourself before integrating.

---

## 5. Model Tiering & Explicit User Consent

Inspect `claude-subagent doctor --json` and `claude-subagent models` before reasoning about tiers:

| Tier | Typical Fit |
|---|---|
| **Fast / Cheap / Local / Free** (`haiku`, local Ollama, free OpenRouter) | Read-only repo search, log compression, link/doc audits, tightly scaffolded mechanical edits |
| **Balanced** (`sonnet`, mid-tier coding models) | Everyday multi-file features, test-fix loops, standard reviews |
| **Strong / Frontier** (`opus`, flagship reasoning) | Subtle concurrency/security bugs, architecture refactors, tangled merges, high-stakes audits |

**Consent rule**: Always default to the user's saved `defaultRoute` (and pre-approved `policies.scenarioOverrides` / `policies.usagePolicy`) with its default effort. When a different tier would save substantial cost/time or break through a hard bug, state the target subtask, exact one-shot flag (`-m`, `--provider`, or `--effort`), and expected tradeoff—and wait for explicit user approval before switching.
