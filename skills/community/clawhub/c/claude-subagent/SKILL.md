---
name: claude-subagent
description: Delegate coding, research, and review work to headless Claude Code workers—single subagents, native Claude Code leads (--agents), or optional multi-session teams with worktree isolation. Use whenever deciding between direct execution and delegation, writing briefs for strong vs. fast/local models, or choosing models across Claude/Ollama/OpenRouter—even if claude-subagent is not named explicitly. Skip trivial one-line edits.
---

# Claude Code Orchestration & Delegation

Start with `claude-subagent doctor --json` and `claude-subagent models` so your plan matches the user's configured route, providers, `policies.usagePolicy`, and `claudeStartup` (`SessionStart` hooks and enabled plugins loaded on `-p` runs).

## Choose the lightest mode that fits
Subagents trade extra token spend and coordination latency for clean context, parallelism, and independent verification. Prefer the lightest option that solves the task cleanly:

1. **Work directly** — quick lookups, 1–3 file edits, or tightly coupled sequential steps.
2. **Single subagent** — shield your context from wide exploration (`--readonly`), noisy test-fix loops, or one isolated feature (`-w`).
3. **Native Claude Lead (`--agents`)** — hand a multi-part goal to one Claude Code session so it coordinates internal `Task`, `SendMessage`, `ListAgents`, `EnterWorktree`, and `Workflow` workers natively (`--forward-subagent-text` is auto-enabled with `--agents`). Best default when multi-agent work runs on Claude Code without cross-provider routing or external merge gates.
4. **Controlled multi-session team (`claude-subagent team`)** — optional advanced mode for explicit per-file ownership/protected-path audits (`--owns`, `--protect`, `team check`), mixed models/providers across workers, or coordinator-controlled serial merges (`team diff` / `team merge`). See [recipes and flags](references/recipes-and-flags.md) for `team` subcommands.

```bash
# Single subagent & follow-up:
claude-subagent -C /repo --readonly "Trace session cleanup and report file:line evidence."
claude-subagent -C /repo -w feat-auth "Fix 401 token handling and run pytest tests/test_auth.py -q."
claude-subagent -C /repo send 1 "Add a regression test for empty Bearer headers."

# Native Claude Lead (one session coordinates typed internal subagents):
claude-subagent -C /repo --agents '{"scout":{"description":"Maps code","prompt":"Read-only codebase scout"},"reviewer":{"description":"Audits diffs","prompt":"Independent bug reviewer"}}' \
  "Investigate the auth regression, implement the fix with tests, and have reviewer audit your diff."
```

## Briefing, messaging & review craft
- **Isolate context, don't simulate org charts.** Use subagents to absorb noisy exploration or run orthogonal workstreams—not hierarchical chains that burn tokens writing status memos. Anchor shared interfaces in a concrete file on disk rather than lossy chat summaries.
- **Brief self-contained by reference.** Workers inherit project `CLAUDE.md` and auto-memory, not your parent chat history—pass user invariants, exact identifiers, and negative constraints verbatim instead of paraphrasing them away, and avoid dangling pronouns, persona fluff, or full-file dumps. Include the goal, exact paths/symbols, raw failing output if any, write scope + stop conditions, exact verification command, and a concise return format (pipe multiline briefs via stdin or `-p -`).
- **Calibrate density to model and task.** Frontier reasoning models work best with concise outcomes, invariants, and closed-loop verification; smaller, faster, or local models need narrower atomic slices, exact files/symbols, ordered steps, explicit stop conditions, and `--json-schema` when strict output shape matters. Ask read-only scouts to return compressed `file:line` findings rather than raw logs.
- **Keep reviews independent and messages terse.** Give a fresh `--readonly` / `--role review` worker the requirement, diff (embed or pipe diffs under `--readonly`, which grants `Read,Grep,Glob` without `Bash`), and concrete risk questions—never the author's conclusion. On follow-ups (`send`, `team send`, `team post`, `SendMessage`), send only actionable state deltas (`file:line`, raw failing output, interface change, verification exit status, or one blocker).
- **Compact intentionally across phases.** Use `send` for surgical follow-ups on the same slice, `fork` to branch an alternative design, and a **fresh session** seeded with verified facts when crossing phases (Research -> Plan -> Implement) or starting an unrelated task.
- Read [team collaboration & prompt craft guide](references/team-topologies.md) for Native Lead vs. Multi-Session Team trade-offs, adaptive prompt shapes, and model-tiering guidance.

## Runtime defaults, consent & verification
- **Preserve native Claude Code defaults.** Plain `claude-subagent -C <dir> "<goal>"` inherits the user's native Claude Code environment (MCPs, Chrome, `CLAUDE.md`, plugins, LSPs, auto-memory, native `Task`/`SendMessage`/`EnterWorktree`, and persistent JSONL transcripts). Add opt-in restrictions (`--bare`, `--ephemeral`, `--strict-mcp`, `--no-chrome`, `--timeout`, `--agent`, or `setup --claude-args`) only when the task or user explicitly asks for them.
- **Get explicit user consent before switching models, providers, or effort.** Stay on the saved `defaultRoute` (and pre-approved `policies.scenarioOverrides` / `policies.usagePolicy`); when another tier would clearly help, explain the tradeoff and propose the exact one-shot `-m` / `--provider` / `--effort` override first.
- **Verify real artifacts yourself.** Check `git status --short`, `git diff --stat`, and actual command exit codes before claiming completion, and integrate or clean up `-w` worktrees.
- Read [recovery](references/exception-handling.md) on timeouts or active-round contention, and [recipes and flags](references/recipes-and-flags.md) for the complete CLI flag and `team` reference. If `claude-subagent` is missing, install via `uv tool install claude-subagent` once authorized; on exit 2 (`SETUP_REQUIRED`), run `claude-subagent setup --discover` and confirm defaults with the user.
