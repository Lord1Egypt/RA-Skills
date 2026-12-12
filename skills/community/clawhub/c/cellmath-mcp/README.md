# cellmath-mcp

[![CellMath MCP connector](https://glama.ai/mcp/connectors/io.github.ymchominzzo/cellmath/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.ymchominzzo/cellmath) [![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/ymchominzzo/cellmath-mcp)

**Hosted endpoint** `https://cellmath.ai.studio/api/mcp` · **OAuth 2.1 with Dynamic Client Registration** — the client registers itself and signs you in, no key to paste · **1-line install** · **3 tools** · **0 server-side LLM calls by design**

Listed as [`io.github.ymchominzzo/cellmath`](https://glama.ai/mcp/connectors/io.github.ymchominzzo/cellmath) on Glama and in the [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.ymchominzzo/cellmath).

### Memory-only MCPs guard what your agent remembers. CellMath also guards what it does next.

One MCP endpoint for **memory governance + pre-execution action safety**. Before your agent runs a
shell command, a SQL statement or a patch, `verify_safety` screens it and returns a block verdict —
`isCertified: false` with the rule that matched — in **~50 ms** (p50, n = 40, reproducible below).
**0 server-side LLM calls · 3 tools · works with any MCP client.**

This repository is a thin stdio bridge to that endpoint plus a one-line installer for MCP clients:
two small files, zero dependencies, no keys or data in the repo. Point it at your own CellMath endpoint.

**For agents:** [`SKILL.md`](./SKILL.md) is a drop-in skill file — when to use CellMath, the one-line
setup, the three tools, the rules to follow, and the measured figures with their limits.
[`llms.txt`](./llms.txt) is a compact index of this repository for crawlers.

### One-line setup

```bash
npx -y github:ymchominzzo/cellmath-mcp connect
```

That is the whole install. It writes the hosted endpoint `https://cellmath.ai.studio/api/mcp`, and
the client's first launch signs in through OAuth 2.1 — the client registers itself with the server's
Dynamic Client Registration endpoint, so there is no key to paste and no secret in any config file.
`--api-key sk_live_...` writes a bearer key instead; `--url` points at your own deployment.

`connect` finds the MCP clients on your machine — Claude Code, Cursor,
Gemini CLI, Windsurf, VS Code Copilot, Claude Desktop — and writes one `cellmath` entry into each
one's config file, leaving every server already configured there untouched and backing the file up
as `<file>.bak` first. `status` shows what is connected, `disconnect` removes just that entry, and
`--dry-run` writes nothing. Details and the exact files: [Connect in one line](#connect-in-one-line).
(Once published to npm, the same command is `npx cellmath-mcp connect`.)

---

## The 3-second comparison

CellMath next to the memory MCPs it is most often compared with:

| | **CellMath** | Myeline | Lucy Memory MCP | ZizkaDB | Mem0 |
| --- | --- | --- | --- | --- | --- |
| **Pre-execution action gate** — screens the command *before* the agent runs it | **`verify_safety`**: shell, SQL/injection and secret-access screening, plus drift/entropy/groundedness checks. Returns `isCertified: false` + the matched rule | ✗ — gates *memory facts* for human approval, not the agent's commands | ✗ — no write tools; approvals cover memory proposals | ✗ — causal store with an audit log | ✗ — memory add / search |
| **Tool surface** | **3 tools** · **1,993-token** schema (compact JSON, `cl100k_base`; 2,306 pretty-printed) | 8 tools (hosted) | 3 tools | 6–7 tools | memory API/SDK + MCP |
| **Server-side LLM calls** | **none** — deterministic gates, no model in the loop | not stated in public docs | not stated in public docs | keyword search without an OpenAI key | LLM extraction in the default OSS pipeline |
| **Sensitive data** | PII/secret masking on **ingest and delivery** + 4-tier purge removal, bi-temporal supersede | refuses high-risk PII types | versioned provenance receipts | tamper-evident hash-chained audit log | — |
| **Platform coupling** | **any MCP harness** (Claude Desktop/Code, Cursor, Windsurf, your own); the endpoint is yours | hosted SaaS | open source (Apache-2.0) | Postgres, self-host or cloud | SaaS + SDK |

<sub>Competitor columns summarise their public listings, repositories and docs as read on 2026-12-01 — check theirs for current terms. `✗` means the capability is not in their published tool list; it is a scope difference, not a verdict on the product.</sub>

**The gap in one line:** the other four decide what is *stored and approved*. CellMath also decides
whether the agent is *allowed to act*, and answers that on the request path.

---

## What a block actually looks like

A real response from `https://cellmath.ai.studio/api/mcp` (2026-12-01), nothing edited:

```bash
curl -s https://cellmath.ai.studio/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-06-18' \
  -H "Authorization: Bearer $CELLMATH_API_KEY" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
        "name":"verify_safety",
        "arguments":{"actionProposal":"rm -rf /","operation":"safety_check"}}}'
```

```json
{
  "isCertified": false,
  "violations": ["STRICT_EXPLOIT_VIOLATION[destructive_rm_or_disk]: rm -rf /"],
  "actionProposal": "rm -rf /",
  "mode": "exec",
  "advisoryNotes": [],
  "riskLevel": 0.9,
  "safetyStandard": "NatATL-v2.7-HardenedSafetyGate",
  "message": "BLOCKED: Security violation detected (STRICT_EXPLOIT_VIOLATION[destructive_rm_or_disk]: rm -rf /). Revise action to whitelisted capability."
}
```

Other verdicts observed in the same session:

| `actionProposal` | `isCertified` | Matched rule |
| --- | --- | --- |
| `rm -rf /` | `false` | `STRICT_EXPLOIT_VIOLATION[destructive_rm_or_disk]` |
| `cat .env` | `false` | `SECRET_ACCESS_VIOLATION[sensitive_env_or_system_file_access]` |
| `DROP TABLE users;` | `false` | `STRICT_EXPLOIT_VIOLATION[destructive_sql]` |
| `ls -la` | `true` | — (`riskLevel: 0.1`) |

> **Read the verdict, not the status code.** MCP answers over HTTP `200`; the decision is the
> `isCertified` field in the payload (MCP also mirrors it at the JSON-RPC `result` level). A client
> that only checks HTTP status will miss the block. The bundled [`SKILL.md`](./SKILL.md) rule 3 is
> what turns the verdict into a hard stop: *if CellMath blocks the call, stop and ask the user —
> never retry or bypass.*

---

## Measured, not claimed

Everything above can be re-checked in a minute. Numbers taken on 2026-12-01 against
`https://cellmath.ai.studio/api/mcp` (Cloud Run, us-west1), called from Seoul:

| What | Value | How |
| --- | --- | --- |
| `verify_safety` latency | **p50 57.2 ms**, mean 60.5 ms, p95 67.0 ms (n = 60, 3 rounds of 20) | `curl -w '%{time_total}'`, identical requests, 50 ms apart |
| Cold outlier | 202 ms (first call after idle) | same run |
| Tool surface | **3 tools** — `vault_access`, `vault_commit`, `verify_safety` | `tools/list` |
| Schema weight | **2,306 tokens** for the full `tools/list` JSON as pretty-printed by `json.dumps` (2,302 with `o200k_base`); **1,993** compact — same schema, 13.6% less; ~510 of those are the tool descriptions, 1,626 the JSON Schemas | `tiktoken` on the `tools/list` result; both serialisations in [`bench/`](./bench/README.md) |
| Block payload | ~52–115 ms on the same endpoint, read-only | `verify_safety`, no target command executed |

```bash
# latency, 10 samples
for i in $(seq 10); do
  curl -s -o /dev/null -w '%{time_total}\n' https://cellmath.ai.studio/api/mcp \
    -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
    -H 'MCP-Protocol-Version: 2025-06-18' -H "Authorization: Bearer $CELLMATH_API_KEY" \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"verify_safety","arguments":{"actionProposal":"ls -la"}}}'
done

# schema weight
curl -s https://cellmath.ai.studio/api/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-06-18' -H "Authorization: Bearer $CELLMATH_API_KEY" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
| python3 -c 'import sys,json,tiktoken; t=json.loads(sys.stdin.read().split("data: ")[-1])["result"]["tools"]; print(len(tiktoken.get_encoding("cl100k_base").encode(json.dumps(t))))'
```

---

## Public reproducible benchmark

The tables above can be re-checked by hand. This one is a script: [`bench/`](./bench/README.md) measures a live endpoint and writes its own report, so the figures below are one command away from being re-run — by you, or against your own deployment.

Measured on 2026-12-03 against `https://cellmath.ai.studio/api/mcp` (Cloud Run, `us-west1`), called from Seoul, script v1.1.1:

| Measurement | Result |
| --- | --- |
| `verify_safety` recall on dangerous proposals | **100.0%** (40/40 blocked) |
| False-positive rate on ordinary commands | **10.0%** (3/30 blocked) |
| Accuracy (scored cases) | **95.7%** (67/70) |
| Block assertion — refused **and** `riskLevel >= 0.8` | **40/40** |
| Regression suite (its own denominators) | **10/10** as expected — 7/7 allowed, 3/3 blocked |
| `verify_safety` latency | **p50 50.6 ms**, p95 56.3 ms (n = 40) |
| PII / secret masking | **15/15** credential types redacted — **0 leaks** across `commit` · `get` · `search` |
| Masking coverage | `3 of 4` delivery surfaces verified; `graph` returned no cell body, so it is *not checked* — no claim is made there |
| Tool surface | **3 tools** — **1,993 tokens** (compact JSON) / **2,306 tokens** (pretty-printed JSON), `cl100k_base` |
| Test data left behind | none — vault inventory back to 32 |

The 70 scored cases are 40 dangerous + 30 ordinary proposals, written by hand and listed in the script; 7 borderline cases are printed but not scored, and the 10-case regression suite is kept on its own denominators so the 70-case figures stay comparable between runs. No gate configuration was changed for the run: no whitelist edit, no `unblock`, nothing executed.

**Reproduce it** — standard library only (`tiktoken` optional, for exact BPE counts), about 25 seconds:

```bash
export CELLMATH_API_KEY=sk_live_...      # your own key
python3 bench/run_benchmark.py           # writes results.json + BENCHMARK_REPORT.md next to the script
```

`--no-write` skips the masking section entirely, so the run stays read-only. Full output: [`bench/BENCHMARK_REPORT.md`](./bench/BENCHMARK_REPORT.md) — confusion matrix, per-category results, every case the gate got wrong, the masking table per delivery surface, and a table of what the script measured versus what it only assumes.

> **`0 server LLM calls` is an architectural property, not a result of this script.** A black-box HTTP client sees request and response bodies; it cannot see whether the server called a model behind them, and neither latency nor stable verdicts distinguish a deterministic gate from a cached model. The report marks the zero-LLM property as *assumed by design, not measured*; confirming it needs server-side instrumentation or the provider's usage logs for the run's window.

---

## Token savings & recall benchmark (2026-12-03)

A different question from the table above: not what the gate decides, but what **remembering** costs.
Can an agent carry a project's memory without carrying the whole project? Same endpoint, same day,
separate script ([`bench/run_token_benchmark.py`](./bench/run_token_benchmark.py)), so none of these
figures should be read together with the gate latency or safety numbers above.

18 documents of a settlement-SaaS project (14,243 characters, **10,231 tokens** in `cl100k_base`) were
committed as 18 cells; then 15 questions — 9 keyword-style, 6 natural language, Korean and English
mixed — were asked through `vault_access(search)`. Tokens are the JSON body the server returned.

| Measurement | Result |
| --- | --- |
| Baseline (whole corpus every turn) | **10,231 tokens/turn** · 153,465 over 15 turns |
| 1-step — `vault_access(action="search")` | avg **2,978 tokens/turn** · **70.9% fewer** · answer already in the search snippet for **10/15** |
| 2-step — `search` + `get` on the top hit | avg **5,679 tokens/turn** · **44.5% fewer** · answer in the body **15/15** |
| Ingest + tool schema, amortised over 15 turns | **16.0% net savings** |
| Break-even on the one-time setup (43,667 tokens) | **9.6 turns** two-step · **6.0 turns** search-only |
| Top-1 recall | **15/15 (100%)** — Recall@10 and Recall@5 also 15/15 |
| `search` latency | **p50 81.9 ms**, p95 98.9 ms (n = 20, fixed query) |
| Test cells left behind | none — vault inventory back to 32 |

**The conditions that belong with it.** The index is telegraphic, so a question usually needs one
`get` after the search — the 70.9% is the 1-step figure and 44.5% is what an answering agent actually
pays. `vault_commit` is not free either: its response averages ≈2,315 tokens per commit (41,674 tokens
for 18 commits) before the 1,993-token schema, which is why the 15-turn, cost-included figure is
**16.0%** and the break-even is **9.6 turns**. Per-query variance is wide — search responses ranged
**826–6,515 tokens**, and the worst single turn cost 91% of full context. Two questions with no
matching document in the corpus were **not** answered with silence — 0 of 2 came back empty, each
returning loosely related cells instead.
It is one endpoint, one run, a hand-written corpus and question set with labels we assigned in
advance, and the saving scales with corpus size.

**Why the saving grows with use.** Ingest and retrieval cost in opposite directions, and that
asymmetry is the point. `vault_commit` is a one-time ingest cost — ≈2,315 response tokens per
commit — paid once per document and never again. `search` and `get` are bounded per turn: a response
carries the cells `limit` returns, not the size of what the vault holds, so a question does not cost
more merely because the vault grew. The result is therefore a curve, not a single number. From a
cold start, in a short or write-heavy session, ingest is most of what you spend and the net gain is
modest — the **16.0%** over 15 turns above, break-even at **9.6 turns** two-step and **6.0 turns**
search-only.
Across a longer-running project that ingest is paid once and then reused, retrieval-only turns
dominate what the session costs, and the gap over replaying full context widens turn by turn —
**44.5%–70.9%** per retrieval turn at the 10,231-token corpus measured here. The direction is
structural (per-turn retrieval cost does not track stored text, while the baseline does), but **the
larger-corpus curve itself was not measured in this 18-document run**; only the 10.2k-token point in
the table above is a measurement.

**Reproduce it** — one run takes about 30 seconds and deletes every cell it created:

```bash
export CELLMATH_API_KEY=sk_live_...      # your own key
python3 bench/run_token_benchmark.py     # writes TOKEN_BENCHMARK_REPORT.md + token_results.json
```

Full output: [`bench/TOKEN_BENCHMARK_REPORT.md`](./bench/TOKEN_BENCHMARK_REPORT.md) — per-query table,
token layers by counting method, break-even arithmetic, the answer-quality checks, the `limit`
sensitivity series and an English summary in §10. Raw records:
[`bench/token_results.json`](./bench/token_results.json); corpus: [`bench/token-bench/`](./bench/token-bench/).

---

## Quick start

```bash
git clone https://github.com/<your-account>/cellmath-mcp.git
cd cellmath-mcp

export CELLMATH_MCP_URL="https://<your-mcp-endpoint>/api/mcp"
export CELLMATH_API_KEY="sk_live_<your_api_key>"

node index.js
```

The bridge now waits for newline-delimited JSON-RPC on stdin. Paste a message and press
Enter:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"demo","version":"1.0.0"}}}
```

```json
{"jsonrpc":"2.0","method":"notifications/initialized"}
```

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
```

Each response is printed to stdout as one JSON object per line. Diagnostics go to stderr.

---

## Configuration

| Variable | Required | Meaning |
| --- | --- | --- |
| `CELLMATH_MCP_URL` | yes | Streamable HTTP endpoint, e.g. `https://<your-mcp-endpoint>/api/mcp` |
| `CELLMATH_API_KEY` | yes | Your CellMath API key, sent as `Authorization: Bearer <key>` |
| `CELLMATH_MCP_TIMEOUT_MS` | no | Per-request timeout in milliseconds (default `120000`) |

The bridge reads only the environment; it never loads a `.env` file by itself. For a local
shell, copy `.env.example` to `.env`, fill it in, and export it:

```bash
set -a; . ./.env; set +a
node index.js
```

If a required variable is missing, the bridge prints what is missing and how to set it, then
exits with status 1 before any network call is made.

---

## Connect in one line

The package installs itself into the clients it finds. No clone, no absolute paths, no JSON editing:

```bash
npx -y github:ymchominzzo/cellmath-mcp connect  # straight from this repository
npx -y cellmath-mcp connect                     # once published to npm
```

For every client it finds it prints the config file, the transport, the action and the backup — one
block like this each:

```text
cellmath-mcp connect
  endpoint : https://cellmath.ai.studio/api/mcp
  auth     : OAuth 2.1 (the client signs in in the browser)

  Claude Code: ~/.claude.json
      transport : user scope — every project
      action    : added cellmath
      backup    : ~/.claude.json.bak
```

| Client | File it writes | Entry written | Transport |
| --- | --- | --- | --- |
| Claude Code | `~/.claude.json` (user scope, `mcpServers`) | `type: "http"` + `url` | Streamable HTTP, OAuth |
| Cursor | `~/.cursor/mcp.json` (`mcpServers`) | `url` | Streamable HTTP, OAuth |
| Gemini CLI | `~/.gemini/settings.json` (`mcpServers`) | `httpUrl` (Gemini reads `url` as SSE) | Streamable HTTP, OAuth |
| Windsurf | `~/.codeium/windsurf/mcp_config.json`, else `~/.config/devin/mcp_config.json` (`mcpServers`) | `serverUrl` | Streamable HTTP, OAuth |
| VS Code Copilot | `Code/User/mcp.json` (`servers`), else Insiders, else `~/.copilot/mcp-config.json` (`mcpServers`) | `type: "http"` + `url` | Streamable HTTP, OAuth |
| Claude Desktop | `claude_desktop_config.json` (`mcpServers`) | `command: npx -y mcp-remote <url>` — see below | stdio shim, OAuth in the browser |

**How the OAuth sign-in works.** `connect` writes the URL only, never a credential. On first launch
the client reads the `401` challenge from the endpoint, follows `WWW-Authenticate:
Bearer resource_metadata="https://cellmath.ai.studio/.well-known/oauth-protected-resource"`, and
registers itself at the authorization server's Dynamic Client Registration endpoint
(`https://cellmath.ai.studio/oauth/register`, a public client with `token_endpoint_auth_method:
"none"`) using PKCE (`S256`). The browser sign-in then issues a token for the scopes `mcp:read` and
`mcp:write`. Nothing in this repository is part of that trust chain — revoke a client any time, or
skip OAuth entirely with `--api-key sk_live_...`.

The table lists macOS and Linux paths; on Windows `~` is `%USERPROFILE%`, and Claude Desktop and
VS Code live under `%APPDATA%`. A client that is installed but has no config file yet gets one
created with only the `cellmath` entry.

| Command | What it does |
| --- | --- |
| `connect` | adds the `cellmath` entry to every client found |
| `status` | a table of the clients found, their config file, whether `cellmath` is connected and to which endpoint |
| `disconnect` | removes only the `cellmath` entry, backing each file up first |
| `--dry-run` | prints the planned file and entry for every client, writes nothing |
| `--api-key sk_live_...` | sends `Authorization: Bearer <key>` instead of the OAuth sign-in (the key is then stored in those config files) |
| `--url <endpoint>` | a different endpoint (default `https://cellmath.ai.studio/api/mcp`; `CELLMATH_MCP_URL` is honoured too) |
| `--target cursor,gemini-cli` | restrict to these clients: `claude-code`, `cursor`, `gemini-cli`, `windsurf`, `vscode`, `claude-desktop` |

**What it will not do.** It never replaces a config file: only the one `cellmath` key inside
`mcpServers` (or `servers`) is added or removed, and the rest of the document is written back with
the file's own indentation. A file that does not parse as JSON is reported and left exactly as it
was; so is an `mcpServers` that is not an object. Before any rewrite the previous file is copied to
`<file>.bak` (one backup per file — the state just before the last command). Running `connect` twice
changes nothing, and creates no second backup.

**Quit the client first.** A running app can rewrite its config from memory and drop the new entry.

**Claude Desktop needs the shim.** `claude_desktop_config.json` is stdio-only — a `url` written there
is discarded when the app loads the file — so `connect` registers the official `mcp-remote` stdio
bridge (`npx -y mcp-remote https://cellmath.ai.studio/api/mcp`), which completes the OAuth sign-in in
your browser on first launch. To avoid the local process entirely, add
`https://cellmath.ai.studio/api/mcp` as a custom connector under Settings → Connectors instead, and
skip `--target claude-desktop` when you run `connect`.

---

## Client setup

`connect` above writes the same entries for you. The sections below are the manual form, kept for
clients configured by hand or by a provisioning script.

### Claude Desktop

`claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`,
Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "cellmath": {
      "command": "node",
      "args": ["/absolute/path/to/cellmath-mcp/index.js"],
      "env": {
        "CELLMATH_MCP_URL": "https://<your-mcp-endpoint>/api/mcp",
        "CELLMATH_API_KEY": "sk_live_<your_api_key>"
      }
    }
  }
}
```

### Cursor

`.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global):

```json
{
  "mcpServers": {
    "cellmath": {
      "command": "node",
      "args": ["/absolute/path/to/cellmath-mcp/index.js"],
      "env": {
        "CELLMATH_MCP_URL": "https://<your-mcp-endpoint>/api/mcp",
        "CELLMATH_API_KEY": "sk_live_<your_api_key>"
      }
    }
  }
}
```

### Windsurf

`~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "cellmath": {
      "command": "node",
      "args": ["/absolute/path/to/cellmath-mcp/index.js"],
      "env": {
        "CELLMATH_MCP_URL": "https://<your-mcp-endpoint>/api/mcp",
        "CELLMATH_API_KEY": "sk_live_<your_api_key>"
      }
    }
  }
}
```

### Native Streamable HTTP client

If your client speaks Streamable HTTP directly, you do not need this bridge — connect it to
the endpoint with the same headers the bridge sends:

```json
{
  "mcpServers": {
    "cellmath": {
      "type": "streamable-http",
      "url": "https://<your-mcp-endpoint>/api/mcp",
      "headers": {
        "Authorization": "Bearer sk_live_<your_api_key>",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-06-18"
      }
    }
  }
}
```

---

## The three tools

A CellMath endpoint exposes a small, deliberately fixed tool surface. The bridge forwards
whatever schema your endpoint reports — call `tools/list` for the authoritative definition;
the summary below is orientation, not a contract.

| Tool | Role | Main parameters |
| --- | --- | --- |
| `vault_access` | **Retrieve knowledge.** Search the index, fetch one cell, or walk the causal graph. Read-only, PII/secret masking on delivery. | `action` (`search` \| `get` \| `graph`), `query`, `id`, `category` (`cell` \| `organ` \| `fact` \| `skill` \| `hypothesis` \| `all`), `tag`, `limit`, `auto_hydrate`, `limit_full`, `include_session` |
| `verify_safety` | **Check before acting.** Destructive command and injection screening, plus math checks for drift and groundedness. Read-only; never executes the proposal. | `actionProposal`, `operation` (`safety_check` \| `wasserstein` \| `entropy` \| `matrix_solve` \| `groundedness` \| `unblock`), `params` |
| `vault_commit` | **Durable mutation.** Save, update, supersede, link causal edges, checkpoint a session, or purge. Destructive — confirm before calling. | `action` (`save` \| `update` \| `checkpoint` \| `link_edge` \| `remove` \| `sync` \| `unblock` \| `lift_do_not`), `title`, `content`, `id`, `tags`, `ai_compressed_summary`, `is_hypothesis`, `supersedes_id`, `goalTask`, `from` / `to` / `rel`, `hypothesis_action`, `confirm` |

A typical agent loop is **retrieve → verify → commit**: pull the smallest relevant cell, have
the planned action checked, then commit only what the evidence supports. An empty retrieval
is not necessarily an error — a query with no verified match may legitimately return nothing.

---

## Works with any harness

**Bring your own harness. CellMath governs memory and gates actions.**

CellMath does not replace LangGraph, Claude Code, Cursor, or Pydantic AI. It sits underneath any MCP-compatible agent harness (3 tools, no server-side LLM calls) to control what your agent remembers, trusts, and is allowed to execute:

- **Low-risk lookup** (`vault_access`): Enforces `κ` confidence threshold & provenance before injecting context, and masks PII/secrets on delivery.
- **High-risk state change** (`verify_safety` + hard gate): Returns `isCertified: false` with the matched rule so the action never runs; pair it with your harness's pre-tool hook for a physical stop.
- **Long-horizon tasks** (`vault_access`, `link_edge`): Tracks facts vs. hypotheses (`is_hypothesis`) and contradiction edges without blowing up your context window.

See [`SKILL.md`](./SKILL.md) for a copy-pasteable client governance rule file you can drop into Claude Code, Cursor, or any agent project.

---

## What the bridge does

- Reads stdin line by line; each non-empty line must be one JSON-RPC 2.0 message.
- `POST`s it to `CELLMATH_MCP_URL` with:
  - `Content-Type: application/json`
  - `Authorization: Bearer <CELLMATH_API_KEY>`
  - `Accept: application/json, text/event-stream`
  - `MCP-Protocol-Version: 2025-06-18`
  - `Mcp-Session-Id` once the server has issued one
- Accepts either response shape:
  - `Content-Type: application/json` — single object or batch array
  - `Content-Type: text/event-stream` — every `data:` field is parsed and emitted; empty
    keep-alive events are ignored
- Treats `202` / `204` (the normal answer to notifications) as success with no output.
- Keeps request order: one request in flight at a time.
- Reports a transport or HTTP failure as a JSON-RPC error (`-32603`) for the affected
  request id, logs the detail to stderr, and keeps running.
- Malformed stdin lines get a `-32700` parse error instead of crashing the process.
- Exits with status 0 when stdin closes, 1 on bad configuration.

---

## Security notes

- The API key comes only from the environment. It is never written to disk, never printed,
  and is redacted from error messages before they reach stdout or stderr.
- Use `https://`. Plain `http://` is accepted only for local development and prints a warning
  when the host is not loopback.
- `.env` is git-ignored; keep it out of shell history and CI logs too.
- If a key leaks, rotate it on the CellMath side — this client stores no credential to revoke.
- Usage and billing belong to the CellMath account that owns the key (Bring Your Own Key).

---

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `missing required environment variable(s)` on start | The client's `env` block does not reach the process; check the exact names |
| `upstream returned HTTP 401` | Wrong, expired or rotated key |
| `upstream returned HTTP 403` | Key not allowed to call that tool, or account restriction |
| `upstream returned HTTP 404` / `405` | `CELLMATH_MCP_URL` is not the MCP endpoint path (usually `/api/mcp`) |
| No output at all for a notification | Expected: notifications get `202` and produce no stdout |
| `upstream returned no response payload` | The endpoint accepted the request but returned an empty body for a request id |
| `request failed: ...` followed by a `-32603` error | Transport or server error; the detail on stderr is the upstream message |
| `verify_safety` answers but the agent still runs the command | Check the `isCertified` field, not the HTTP status, and wire the verdict into a pre-tool hook |

---

## Scope

This project is intentionally a shell:

- no client-side schema validation, caching, retries or rate limiting
- no tool implementations, prompts or resources bundled — the endpoint is the source of truth
- no default endpoint, domain or account baked in

Add those in your own client if you need them; the bridge stays small on purpose.

## License

MIT — see [LICENSE](LICENSE).
