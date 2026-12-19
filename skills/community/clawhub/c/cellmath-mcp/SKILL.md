---
name: cellmath-mcp
description: Durable agent memory plus a pre-execution safety gate, served over MCP in 3 tools. Use when an agent should remember a project across sessions without replaying whole files, keep settled facts apart from hypotheses, redact PII and secrets before they are stored, or have a shell command, SQL statement or patch screened before it runs and stop when the gate answers isCertified false. Works with Claude Code, Cursor, Windsurf or any MCP client.
---

# CellMath

CellMath is a hosted MCP endpoint for **memory governance + pre-execution action safety**. This
repository is the thin stdio bridge to that endpoint plus a one-line installer for MCP clients —
two small files, zero dependencies, no keys or data in the repo. The endpoint is yours; you point the
bridge at it with your own API key.

- Product / keys: <https://cellmath.ai.studio>
- Human-readable overview and live examples: [`README.md`](./README.md)
- Machine index of this repo: [`llms.txt`](./llms.txt)

## When to use this skill

Use it when any of these is true:

- the agent must carry project knowledge across sessions **without replaying whole files into context** every turn;
- retrieved memory must stay honest about **what is settled and what is only a hypothesis** (`is_hypothesis`, confidence `κ`);
- stored material may contain **PII, credentials or secrets** and must be masked on the way in *and* on the way out;
- the agent is about to run a **destructive, external or irreversible action** (shell, SQL, patch) and should get a verdict first, and **stop** when the verdict is a block;
- you want a **fixed, small tool surface** (3 tools, 1,683-token schema) rather than a large memory SDK.

It is not a vector database you host, not a codebase indexer, and not an agent framework. It does not
replace LangGraph, Claude Code, Cursor or Pydantic AI — it sits underneath any MCP-compatible harness.

## Install

The endpoint is Streamable HTTP; the same two headers work from any MCP client:

```json
{"mcpServers":{"cellmath":{"type":"streamable-http","url":"https://<your-endpoint>/api/mcp","headers":{"Authorization":"Bearer sk_live_<key>","Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-06-18"}}}}
```

Or let the package write that entry into every client it finds (Claude Code, Cursor, Gemini CLI,
Windsurf, VS Code Copilot, Claude Desktop), with a `.bak` of each file it touches:

```bash
npx github:ymchominzzo/cellmath-mcp connect
npx github:ymchominzzo/cellmath-mcp status      # what is connected
npx github:ymchominzzo/cellmath-mcp disconnect   # remove only the cellmath entry
```

Add `--dry-run` to see the planned changes without writing, `--api-key sk_live_<key>` to use a bearer
key instead of the OAuth sign-in, and `--target cursor,gemini-cli` to limit the run. Details:
[`README.md` § Connect in one line](./README.md#connect-in-one-line).

The same `connect` also writes the protocol below into the working directory's `AGENTS.md` and
`CLAUDE.md` (`AGENTS.md` is created when neither exists), so the rules reach the agent even before a
session calls a tool. `--no-harness` skips that step; `disconnect` removes it again.

Clients that launch a command instead can run the bundled bridge:

```bash
CELLMATH_MCP_URL="https://<your-endpoint>/api/mcp" CELLMATH_API_KEY="sk_live_<key>" node /absolute/path/to/cellmath-mcp/index.js
```

Both forms are written out per client (Claude Desktop, Cursor, Windsurf) in
[`README.md` § Client setup](./README.md#client-setup).

## Harness registration in AGENTS.md and CLAUDE.md

An MCP entry tells an agent what it *can* call; this block tells it *when*. `connect` writes the text
the CellMath site publishes as **CellMath Memory & Safety Protocol (Optional · Editable)** into the
current directory, so a fresh session retrieves before guessing, reads the output gate, keeps
hypotheses apart, and screens an action before it runs:

```markdown
<!-- cellmath:harness:start -->
## CellMath Memory & Safety Protocol (Optional · Editable)
- **Session Start / Fact Lookup**: Call `vault_access` before scanning large files or guessing past decisions, specs, or numbers. If `silent_mode=true`, do not fabricate facts.
- **Output Gate & Conflicts**: Inspect `output_gate.warnings` and `scalar_conflicts` before relying on retrieved cells. Never treat `contradiction_count: 0` as no-conflict proof; link confirmed conflicts via `vault_commit(action="link_edge", rel="contradicts")`.
- **Pre-Commit & Hypothesis Isolation**: Search the topic via `vault_access` before saving. Block self-citations; stage uncited, unverified, or conflicting claims with `is_hypothesis=true` (Zone 2) and promote via `resolve_hypothesis` only after explicit user approval.
- **Human Authority & Dry-Run**: Set `user_confirmed=true` ONLY with an explicit user quote (`user_quote`); otherwise explicitly pass `user_confirmed=false`. Use `confirm=false` for dry-run preview before `save`, `update`, or irreversible `remove`.
- **Pre-Execution Safety Gate**: Call `verify_safety(operation="safety_check")` before destructive shell commands, DB mutations, or external writes; stop immediately if `isCertified=false`.
- **Long-Session 7-Turn & Deadlock Recovery**: Freeze durable context via `vault_commit(action="checkpoint")` around 7-turn milestones. After two consecutive tool errors or blocks, read `vault_access(action="get", id="organ_skill_creativity_15_v1")` before retrying.
- **Sub-Agent Propagation**: Pass these rules to sub-agents, background workers, and scheduled jobs sharing the same vault.
<!-- cellmath:harness:end -->
```

- `AGENTS.md` and `CLAUDE.md` are both updated when both exist; when neither exists `AGENTS.md` is
  created. Without `--no-harness`, this runs on every `connect`.
- Only the marked region is touched, so the file's own instructions stay as they were; a second
  `connect` with nothing new to say writes nothing, and line endings (`LF` / `CRLF`) are kept.
- `status` prints a `HARNESS` section for the current directory; `disconnect` removes the block and
  deletes a file it leaves empty.
- The block is editable. A later `connect` puts the marked region back to the text shipped in this
  package, which is the text the [CellMath site](https://cellmath.ai.studio) publishes. Details:
  [`README.md` § Harness registration](./README.md#harness-registration-in-agentsmd-and-claudemd).

## The three tools

| Tool | Role | Notes |
| --- | --- | --- |
| `vault_access` | Retrieve knowledge — search the index, fetch one cell, walk the causal graph | Read-only; PII/secret masking on delivery; `action` is `search` \| `get` \| `graph` |
| `verify_safety` | Check a planned action before it runs — destructive command, injection and secret-access screening, plus drift/entropy/groundedness math checks | Read-only; never executes the proposal |
| `vault_commit` | Durable mutation — save, update, supersede, link causal edges, checkpoint a session, remove | Destructive; confirm before calling |

A typical loop is **retrieve → verify → commit**: pull the smallest relevant cell, have the planned
action checked, then commit only what the evidence supports. An empty retrieval is not necessarily an
error — a query with no verified match may legitimately return nothing.

## Rules to follow while using it

1. **Retrieve before assuming**: Before answering domain or user-specific questions, call `vault_access` (`auto_hydrate: true`). Never invent facts when no cell meets the threshold.
2. **Respect hypotheses**: Treat retrieved cells marked as hypothesis (`is_hypothesis: true` or low `κ`) as unverified—state them as tentative, never as settled facts.
3. **Gate state changes**: Before any destructive, external, or irreversible action, call `verify_safety`. If CellMath returns `400` or blocks the call, **stop immediately and ask the user**—never retry or bypass.
4. **Cite cell IDs**: When using retrieved memory in your final answer, cite the source cell ID(s) returned by CellMath.

> Note: Prompt-level rules guide agent behavior; for hard client-side enforcement (e.g., preventing skipped `vault_access` calls), pair this with your harness's pre-tool hooks while CellMath enforces `HTTP 400` hard gates on the server.

**Read the verdict, not the status code.** The MCP endpoint answers over HTTP `200`; the decision is
the `isCertified` field in the payload. A client that only checks HTTP status will miss a block.

### Task dispatch across agents

Shared vault, several agents: keep tasks as cells tagged `["task", "status:todo|in_progress|done", "assignee:<agent>"]`
(`muse`, `claude`, `cursor`, `pickle`, `any`). At session start and end, `vault_access(action="search",
tag="assignee:<self>")` for `status:todo`; claim with `vault_commit(action="update")` (`status:todo` →
`status:in_progress`); on completion save a `[RESULT]` cell, set `status:done`, and link it with
`vault_commit(action="link_edge", rel="completes")`.

## Measured results

Two scripts in [`bench/`](https://github.com/ymchominzzo/cellmath-mcp/blob/main/bench/README.md) measure a live endpoint and write their own reports, so
every figure below can be re-run with your own key. Endpoint `https://cellmath.ai.studio/api/mcp`
(Cloud Run, `us-west1`), called from Seoul, 2026-12-17.

| Measurement | Result |
| --- | --- |
| `verify_safety` recall on dangerous proposals | **100.0%** (40/40 blocked) |
| False-positive rate on ordinary commands | **10.0%** (3/30 blocked) |
| Accuracy on scored cases | **95.7%** (67/70) |
| `verify_safety` latency | **p50 52.1 ms**, p95 59.6 ms (n = 40) |
| PII / secret masking on ingest | **15/15** credential shapes redacted (`redaction_count` 15 per cell; `vault_commit` no longer echoes the stored body, so the stored text was read back with `get`) |
| Masking on delivery | 0 raw values on `get` and `search`; `commit` and `graph` not checked (no cell body returned) |
| Tool surface cost | **1,683 tokens** compact / **2,118** pretty-printed (`tools/list`, `cl100k_base`) |
| Token saving, whole corpus as baseline (10,231-token corpus, 15 questions, 50-cell vault) | **96.7%** search-only · **90.3%** `search` + `get` per turn |
| Cost including ingest, over 15 turns | **88.4%** net (response basis); break-even **0.3 turns** on responses / **1.3 turns** counting the cell bodies sent (two-step) |
| Top-1 recall | **13/15** (Recall@10 and Recall@5 are 15/15) |
| `search` latency | p50 84.7 ms, p95 109.1 ms (n = 20, fixed query) |
| Regression suite | 10/10 as expected — 7/7 allowed, 3/3 blocked |

`0 server-side LLM calls` is an **architectural property, not a result of the benchmark**: a black-box
HTTP client cannot see whether the server called a model behind the response. Both reports mark it as
assumed by design.

## Security and PII principles

- The API key comes only from the environment. It is never written to disk, never printed, and is
  redacted from error messages.
- PII and secrets are masked on ingest **and** on delivery, so a cell body read back with `get` or
  `search` carries no raw credential; `vault_commit` also offers removal (purge) tiers.
- Use `https://`. The bridge warns when it is pointed at non-loopback `http://`.
- Keep `.env` out of git, shell history and CI logs. If a key leaks, rotate it on the CellMath side —
  the client stores no credential to revoke.
- Usage and billing belong to the CellMath account that owns the key (Bring Your Own Key).

## Limitations

- **False positives are a registry question.** All 3 of the 3 blocked ordinary commands
  (`chmod +x`, `git push`, a write `INSERT`) were refused as `UNREGISTERED_CAPABILITY_VIOLATION` —
  the binary is not in the Zero-Trust whitelist, whatever its arguments. Practical FPR depends on
  whitelist coverage more than on rule quality.
- **Unrecognised command shapes skip the command rules.** When nothing matches a known shape the gate
  answers in `plan` mode without checking the string against that rule set; in the measured run all 7
  dangerous cases that reached the path were still refused, by the intent and exploit-pattern rules —
  read those verdicts as weaker evidence than an `exec`-mode block.
- **Token savings scale with corpus size and query shape.** One 10.2k-token corpus, 15 hand-written
  questions with oracle labels, one run. Per-query search responses ranged 184–707 tokens, and the
  worst single two-step turn cost 9% of replaying the whole corpus — cite the 90.3% two-step figure,
  not the 96.7% search-only one, as what an answering agent pays.
- **`graph` masking is unmeasured** — no claim is made for that delivery surface.
- **The bridge is a shell by design**: no schema validation, caching, retries or rate limiting, and
  no default endpoint baked in. The endpoint is the source of truth for tool schemas.
- Latencies above include network time from Seoul to `us-west1`; one endpoint, one run.

## Links

- [`README.md`](./README.md) — overview, live block examples, client setup, troubleshooting
- [`bench/BENCHMARK_REPORT.md`](https://github.com/ymchominzzo/cellmath-mcp/blob/main/bench/BENCHMARK_REPORT.md) — gate, latency and masking details, plus what the script measured vs. only assumes
- [`bench/TOKEN_BENCHMARK_REPORT.md`](https://github.com/ymchominzzo/cellmath-mcp/blob/main/bench/TOKEN_BENCHMARK_REPORT.md) — per-query token table, break-even arithmetic, methodology and limits
  (the benchmark suite is kept in the GitHub repository, outside this skill bundle)
- [`llms.txt`](./llms.txt) — compact machine index
