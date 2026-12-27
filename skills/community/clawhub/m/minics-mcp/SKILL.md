---
name: minics-mcp
description: "Model Context Protocol server for MiniCS — `minics mcp` exposes retrieval, document ingestion/indexing, datasets, grounded proxy completions, eval and skills as MCP tools over stdio, streamable HTTP or SSE; `minics mcp --autoconfig` detects agent environments (Hermes/Codex/Claude/OpenCode/OpenClaw/.agents/.mcp.json) and adds the minics entry. Use when wiring MiniCS into an MCP-capable agent or calling MiniCS tools from another agent."
---

# MiniCS MCP server

`minics mcp` turns the core MiniCS capabilities into **Model Context Protocol**
tools so any MCP-capable agent (Hermes, Codex, Claude, OpenCode, OpenClaw, Pi
extensions, custom clients) can retrieve, ingest, evaluate and run grounded
completions without shelling out to the CLI.

The MCP SDK is an **optional dependency** (the core stays light):

```bash
pip install 'minichat-studio[mcp]'
```

## Run the server

```bash
minics mcp                                   # stdio (default; what agents spawn)
minics mcp --transport http --host 0.0.0.0 --port 8767   # streamable HTTP → /mcp
minics mcp --transport sse  --host 0.0.0.0 --port 8767   # legacy SSE → /sse
minics --home /data mcp                      # explicit store
```

- **stdio** is the default and the transport used by agent configs.
- **http** (streamable HTTP) and **sse** are for remote/container agents; the
  endpoints are `http://<host>:8767/mcp` and `http://<host>:8767/sse`.
- Without the `mcp` extra installed, `minics mcp` exits with an actionable
  message (`pip install 'minichat-studio[mcp]'`) — `--autoconfig` still works.

## Tools

| Tool | Arguments | What it does |
| --- | --- | --- |
| `retrieve` | `query`, `top_k`, `use_rag`, `use_graph`, `collection`, `document_ids`, `rerank` | Hybrid retrieval (vector + graph + optional rerank) → chunks, citations, context text and diagnostics (per-channel ids/hits, rerank reason). |
| `documents_import` | `path`, `title`, `tags`, `index=true` | Import a local document (PDF/TXT/Markdown/DOCX/LaTeX) and index it (vector + graph) by default. |
| `documents_list` | `search`, `status`, `limit` | List or search imported documents. |
| `documents_index` | `ref`, `contextual=false` | Index one document by id/public_id; `contextual=true` prepends identity phrases (uses the env cloud LLM when configured, deterministic fallback otherwise). |
| `datasets_list` | — | List datasets. |
| `datasets_create` | `name`, `description` | Create a dataset. |
| `entries_list` | `dataset`, `status`, `search`, `limit` | List ChatML entries (`draft`/`in_review`/`approved`/`rejected`). |
| `proxy_chat_completions` | `messages`, `model`, `rag`, `minics` | Grounded OpenAI-style completion through the proxy app (`rag` contract or legacy `minics` options); returns the full JSON response with `grounding.sources`. |
| `eval_run` | `golden` (list of `{id, query, spans}`), `k`, `suite_name` | Run `minics.eval.EvalSuite` against the store retriever → metrics, per-query rows, JSON report. |
| `skills_list` | — | List the bundled MiniCS agent skills with install status. |

All tools return JSON payloads (also available as MCP structured content).

## Autoconfiguration: `minics mcp --autoconfig`

Detects agent environments and adds/updates **only** the `minics` MCP entry
(`minics mcp`), never touching other services or other config keys.

```bash
minics mcp --autoconfig            # DRY-RUN by default: prints planned changes
minics mcp --autoconfig --apply    # writes the changes
minics mcp --autoconfig --apply --json   # machine-readable result
minics --home /data mcp --autoconfig --apply  # entry carries --home /data
```

Recognised targets (detected by presence of the config/directory):

| Target | Path | Format |
| --- | --- | --- |
| `hermes` | `~/.hermes/config.yaml` (`HERMES_HOME`) | YAML `mcp_servers.minics: {command, args}` (comments preserved) |
| `codex` | `~/.codex/config.toml` (`CODEX_HOME`) | TOML `[mcp_servers.minics] command/args` |
| `claude` | `~/.claude.json` or `~/.claude/settings.json` | JSON `mcpServers.minics` |
| `opencode` | `~/.config/opencode/opencode.json` (XDG) | JSON `mcp.minics: {type: "local", command: [...], enabled: true}` |
| `openclaw` | `~/.openclaw/mcp.json` (`OPENCLAW_HOME`) | JSON `mcpServers.minics` |
| `agents-global` | `~/.agents/mcp.json` | JSON `mcpServers.minics` |
| `project-mcp` | `<cwd>/.mcp.json` | JSON `mcpServers.minics` |
| `project-agents` | `<cwd>/.agents/mcp.json` | JSON `mcpServers.minics` |

Safety properties:

- **Dry-run by default** — nothing is written unless `--apply` (`--dry-run`
  overrides `--apply`).
- **Idempotent** — re-running reports `noop` and leaves files byte-identical.
- **Only the `minics` entry** is added/updated; malformed JSON/TOML/YAML or
  unexpected shapes make the target `skip` (file untouched); after every edit
  the config is re-parsed and compared (other keys must be unchanged).
- The command written is the `minics` console script next to the running
  interpreter (or `minics` on PATH, else `python -m minics`).

Remote transports are configured manually: point the agent at
`http://<host>:8767/mcp` (the `--autoconfig` entries use local stdio).

## Docs and tests

Full contract (tools, transports, autoconfig formats, troubleshooting):
`docs/mcp.md`. Tests: `tests/test_mcp_server.py` (real stdio/HTTP/SSE handshake
with the committed client `tests/mcp_test_client.py`) and
`tests/test_autoconfig.py` (isolated sandbox: create → re-run no-op).
