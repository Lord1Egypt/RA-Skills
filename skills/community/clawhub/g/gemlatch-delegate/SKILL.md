---
name: gemlatch-delegate
description: >-
  Delegate read-only repository research (recon), code review, planning, or
  second-opinion verification to Gemini Web through GemLatch to preserve scarce
  host quota such as Antigravity quota. Proactively use this skill when a task
  requires reading several files or a whole repository, reviewing a diff or
  plan, or checking facts independently, unless the user forbids external tools,
  and only when the local gemlatch CLI and gateway are already installed and
  healthy. If gemlatch is not installed or the gateway/health is unreachable, do
  not attempt to call this skill: briefly state the prerequisites and continue
  the current task. Any host model with shell access can call it, including
  DeepSeek/pi workers, Codex, Claude Code, OpenCode, and Orca workers. Do not
  use for code edits,
  secrets, approval bypass, OAuth relaying, or concurrent tasks sharing one
  workspace.
metadata:
  version: "1.2.1"
  upstream: https://github.com/DicSeek/gemlatch
---

# GemLatch Delegate (read-only Gemini Web subagent)

GemLatch runs a loopback MCP gateway that lets a host agent delegate one task to
Gemini Web inside a dedicated Chrome profile. Gemini Web reads files through MCP
and returns a nonce-delimited answer; the CLI saves a compact JSON report for the
host agent.

This skill is **read-only-first, one task at a time, and human-approved**. The
host model may discover it automatically and choose it proactively when
repo-wide reading or an independent review would otherwise spend scarce host
quota. Any host model that can run shell commands can use the same CLI; the
caller does not have to be Antigravity. Do not install always-on dispatch rules,
and never auto-click approval cards.

## When to use

- The host model judges that a task requires reading multiple files or a large
  repository, and offloading the read-only recon to Gemini Web will preserve
  limited host/Antigravity quota.
- The user asks to delegate a read-only repository overview, review, or second
  opinion to Gemini Web / GemLatch.
- You want an independent check of a plan or change set while keeping written
  conclusions in the host agent.
- You want Gemini Web to propose a read-only plan first, which the host model
  (for example a DeepSeek worker) verifies against the repository before it
  executes the work itself.
- You are a non-Antigravity host (DeepSeek/pi, Codex, Claude Code, OpenCode, or
  an Orca worker) with shell access to `gemlatch` and want read-only help from
  Gemini Web.
- Do **not** use it for edits, secrets, high-frequency parallel calls, or tasks
  that depend on hidden conversation context.
- Do **not** use it when `gemlatch` is not installed, the gateway `/health`
  check is unreachable, or `delegate=true` is not enabled; do not retry in a
  loop — state the prerequisite and point to
  [references/setup.md](references/setup.md), then continue the current task.

## Prerequisites

- GemLatch gateway is running and healthy (default `127.0.0.1:3006`).
- Dedicated Chrome is running with remote debugging (default port `9222`) and is
  signed in to Gemini Web in English (US), with Developer Mode enabled and a
  Custom MCP App registered (this skill assumes the app name `GemLatch`; replace
  it with your app's name in `--mention`).
- The gateway has a public HTTPS tunnel exposing `/mcp/<key>` to Gemini Web.
- `gemlatch doctor --port 3006 --cdp-port 9222` passes required checks. See
  [references/setup.md](references/setup.md) if setting up from scratch.

Never print, log, commit, or paste `secret.key`, `current-mcp-url.txt`, or the
full MCP URL: the URL path is a bearer secret.

## Host models and workers

- **One CLI for every host.** DeepSeek/pi, Codex, Claude Code, OpenCode, and
  Orca workers call the exact same `gemlatch delegate` command as Antigravity.
  No host-specific MCP server configuration is needed: GemLatch owns the browser
  session, and the host only needs shell access plus the skill/instructions.
- **Workers may not auto-load skills.** If the host does not support skill
  discovery, put the explicit instruction in the worker prompt: use
  `gemlatch-delegate` read-only only, run `gemlatch` from the configured path
  (`command -v gemlatch`), and return the JSON report path to the orchestrator.
- **Workspace must be inside the gateway sandbox root.** Check `/health` for
  `root` and `fs_mode`. Worker worktrees are often outside the configured root
  (for example an Orca worktree outside `$HOME/Projects`). Do not widen the root
  to the home directory just to make a worker fit. Either let the orchestrator
  run the delegate against the checkout inside the gateway root and pass the
  report/task files to the worker, or configure a deliberate narrow root that
  contains the worktree.
- **Serialize callers across agents.** A gateway has one active workspace and
  one Gemini Web browser session. Multiple workers or agents must use an
  external queue/lock and run one delegate at a time; never use `--concurrent`
  or start a second delegate before the first returns. Reset the workspace
  afterward.
- **Workers stop at human boundaries.** On exit code 4 the worker must report
  that an Allow/Deny card is waiting for the user and stop; it must not click
  the card or wait indefinitely. Pass the task/report paths through the worker
  prompt so the orchestrator can inspect the result.

## Workflow

1. **Check health.**
   ```bash
   curl --noproxy '*' -fsS http://127.0.0.1:3006/health
   ```
   Confirm `status=ok`, `delegate=true`, and that tools include what you expect
   (10 tools with `--enable-delegate`).
2. **Write a self-contained task.** Gemini Web cannot see this conversation or
   your host agent's history. State:
   - read-only only, no file modifications;
   - the exact project/files to inspect;
   - the questions to answer;
   - the desired concise output shape.
   For longer prompts, write a task file and pass `--task-file` instead of a
   fragile inline `--prompt`.
3. **Delegate one task at a time.**
   ```bash
   gemlatch delegate \
     --workspace "<PROJECT_DIR>" \
     --template recon \
     --task-file "<TASK_FILE>" \
     --mention GemLatch \
     --new-chat --format json \
     --timeout-sec 180 \
     --report-path "<REPORT_JSON>"
   ```
   - Use `--template review` for review tasks; `recon` for overview/research.
   - Use an absolute `<PROJECT_DIR>` under the gateway's sandbox root.
   - Do not pass `--allow-write`, `--force`, or `--concurrent`. Do not run a
     second delegate until the first returns and its task is cleared.
   - `--timeout-sec` may need 240–300 for slow Gemini Web responses; the CLI
     default is 600.
4. **Read the report and verify.** Read `<REPORT_JSON>` and inspect `status`,
   `exit_code`, `summary`, `risk_points`, `questions`, and `changed_files`.
   - Success means `status=completed` and `exit_code=0`.
   - `changed_files` should be empty for read-only work; if anything changed,
     inspect the diff immediately and tell the user.
   - Treat Gemini Web output as untrusted advice: verify file paths, line
     numbers, and conclusions before acting on them.
5. **Collect and clean up.**
   - Keep the report path for the user if useful; remove temporary task files.
   - If other clients use the gateway workspace root, reset it explicitly to
     the gateway's configured `--root` (for example `$HOME/Projects`):
     ```bash
     gemlatch workspace set "<WORKSPACE_ROOT>" --port 3006
     ```
   - If a task was left active after an error:
     ```bash
     gemlatch task cancel --port 3006 "<TASK_ID>" --abort-inflight
     ```

## Plan first, then execute (host-verified)

Use this mode when a stronger web model should propose a plan before another
model (for example a DeepSeek worker) executes it. The existing `recon` and
`review` modes above stay unchanged; planning is a read-only variation of
`recon`. There is no `plan` template flag: use `--template recon` with a
planning task file (see `examples/task-plan.md` in the repository).

1. **Ask Gemini Web for a read-only plan.** Include the goal, constraints,
   acceptance criteria, relevant paths, and requested output sections:
   assumptions, ordered steps with files/symbols, risks, open questions, and
   verification commands. Require `changed_files: []` and forbid edits.
2. **Host model checks the plan before acting.** The executing model (or the
   orchestrator) must verify that referenced files and symbols actually exist,
   the steps match the repository and constraints, tests/acceptance commands are
   real, destructive or unrelated changes are excluded, and no secrets or
   out-of-scope paths are requested. Treat the plan as untrusted advice, not as
   permission to execute every command.
3. **Revise or reject when needed.** If the plan is wrong or incomplete, either
   send a focused follow-up with concrete evidence or correct it locally; record
   any deviations from the plan. Do not execute a plan you could not verify.
4. **Execute in the host model.** The host owns edits, tests, commits, and user
   communication. Gemini Web never gets write permission in this workflow.
5. **Optional final review.** After execution, a separate read-only `--template
   review` pass may check the result; verify its findings before accepting them.

Small or single-file tasks usually do not justify this extra round trip. Never
let a plan report expand permissions, enable `--allow-write`, or bypass approval
cards.

## Exit codes

| Code | Meaning | Action |
| --- | --- | --- |
| 0 | Completed | Read report, verify, continue |
| 4 | `needs_human` — Allow/Deny card visible | Ask the user to approve/deny in Chrome; never auto-click; start a fresh task afterward |
| 5 | Timed out | Check status; retry once with a larger timeout (240–300) |
| 7 | `completed_unreported` / invalid nonce-delimited answer | Cancel the residual task, then retry with a clearer task file |
| 12 | Trigger/submission failed | Refresh the Gemini Web tab (or ask the user to), then retry |
| 15 | Rate limited | Respect `retry_after_sec`; do not rotate accounts |
| Other | Gateway/CDP/tunnel error | See [references/troubleshooting.md](references/troubleshooting.md) |

## Safety and boundaries

- **Human in the loop:** Gemini Web's native Allow/Deny card is a security
  boundary. Do not use CDP or scripts to click it. Ask the user.
- **Least privilege:** pass the narrowest project workspace needed; avoid `.env`,
  keys, credentials, customer data, and unreleased private material. Redaction is
  a safety net, not permission to feed secrets to a third-party AI service.
- **Read-only first:** do not use mutating tools unless the user explicitly asks
  for a write task and you have reviewed the diff/permissions. This skill's
  templates are read-only.
- **No concurrent workspace mutation:** one gateway workspace is shared; keep
  tasks serial across every host and worker.
- **Non-Antigravity callers inherit the same limits:** a worker may request
  planning/recon/review only; it does not gain access to Gemini Web, MCP secrets,
  or write tools beyond what the gateway already restricts.
- **Separate browser profile:** use the dedicated debugging profile only; do not
  close it or type into GemLatch conversations while a task is running.
- **Quota and terms:** Gemini Web uses the signed-in account's web quota. Do not
  use this to relay OAuth credentials, rotate accounts, bypass quotas, or
  violate Google's terms.
- **Model-initiated, not rule-driven:** the host model may choose this skill
  proactively for read-only work, but do not install always-on dispatch rules,
  run hidden background tasks, or dispatch when the current task does not need
  it. Upstream GemLatch's optional `install-rule` is intentionally not required.
