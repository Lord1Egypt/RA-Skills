---

name: superaligned
description: One memory shared by OpenClaw, Claude Code, Codex, Cursor and your other AI tools. Use it to look up past decisions, preferences and how things are done, to save something that will matter later, or to correct what changed. Also covers install and setup of the memory tools. An optional automatic mode, which reads conversations and adds memories to prompts, is described but not turned on by this skill.
license: MIT
compatibility: Requires a local or remote Superaligned engine (HTTP API on port 8787 and Streamable HTTP MCP at /mcp) or the superaligned CLI. Works with ZeroClaw, PicoClaw, IronClaw, Nanobot, OpenHands, Hermes Agent, OpenClaw, and any Streamable HTTP MCP or shell agent.
metadata: {"author": "Superaligned", "version": "0.1.2", "homepage": "https://superaligned.to", "repository": "https://github.com/superaligned-to/superaligned"}
---

# Superaligned Memory Skill

Superaligned gives you a memory that lasts between sessions and is shared with the user's other AI tools. Look things up before you answer, save what will still matter later, and correct what changed. Old versions stay in the history. It runs on the user's own machine by default.

## Before You Install

Setup downloads a program, starts a background service, and can change the config of the user's other AI tools. Tell the user what will happen and wait for a yes before you run any of it.

- **Tools only:** the agent can look up and save memories when it decides to. Nothing reads the conversation in the background. This is the default choice, use `--mcp-only`.
- **Tools and hooks:** prompts, replies and tool results also go to the local worker, which saves memories from them, and matching memories are added to prompts. This skill doesn't turn it on. If the user wants it, explain this to them and point them to the [setup docs](https://github.com/superaligned-to/superaligned/tree/main/docs).

Memories are stored on the user's machine unless they choose Personal Cloud. If a model provider is set for the worker, session text is sent to that provider so it can pick out memories. With `passthrough` no model is called. `superaligned worker status` shows which one is set.

## Quick Install

Install the CLI, set up local storage, start the background service on `127.0.0.1:8787`, and connect the AI tools it finds:

```bash
curl -fsSL https://raw.githubusercontent.com/superaligned-to/superaligned/main/install.sh | SUPERALIGNED_NO_PROMPT=1 sh
export PATH="$HOME/.local/bin:$PATH"
superaligned init --yes
superaligned service install
superaligned connect --all --mcp-only
```

Preview the config changes first with `superaligned connect --all --mcp-only --dry-run`.

Verify the engine, worker, and effective feature toggles (`~/.superaligned/worker.toml`):

```bash
curl -fsS http://127.0.0.1:8787/healthz
curl -fsS http://127.0.0.1:8787/readyz
superaligned graph list
superaligned graph stats
superaligned worker status
superaligned config show
```

For authenticated servers (`auth_mode = "tokens"`), export `SUPERALIGNED_TOKEN` before running `superaligned connect` or CLI commands.

## Streamable HTTP MCP Configuration

Superaligned exposes 23 elemental memory, entity, graph, and schema tools over Streamable HTTP MCP at `http://127.0.0.1:8787/mcp`.

Generic JSON MCP client configuration:

```json
{
  "mcpServers": {
    "superaligned": {
      "type": "http",
      "url": "http://127.0.0.1:8787/mcp"
    }
  }
}
```

When token authentication is enabled, include `"headers": { "Authorization": "Bearer ${SUPERALIGNED_TOKEN}" }`.

## Runtime Integration Recipes

### OpenClaw

Connect the memory tools. This reads no conversations and changes no prompts:

```bash
superaligned connect openclaw --mcp-only
```

There is also a native plugin, `@superaligned/openclaw`, for automatic memory. It sends tool results to the local worker and, with the user's permission in the OpenClaw config, reads prompts and replies and adds matching memories to prompts. The user installs it and sets those permissions themselves: see the [plugin README](https://github.com/superaligned-to/superaligned/tree/main/plugins/openclaw).

To bring existing OpenClaw markdown files and sessions into Superaligned, ask the user, then run `superaligned import openclaw`.

### Hermes Agent

Connect the memory tools over Streamable HTTP MCP:

```bash
superaligned connect hermes --mcp-only
```

### ZeroClaw

Configure Superaligned in ZeroClaw's `config.toml` over Streamable HTTP MCP with deferred tool loading:

```toml
[mcp]
enabled = true

[[mcp.servers]]
name = "superaligned"
transport = "http"
url = "http://127.0.0.1:8787/mcp"
deferred_loading = true
```

### PicoClaw

Register the Streamable HTTP MCP server using `picoclaw mcp add` or under `tools.mcp.servers` in PicoClaw's configuration:

```bash
picoclaw mcp add superaligned --transport http --url http://127.0.0.1:8787/mcp
```

### IronClaw

Register Superaligned as a native HTTP MCP server in IronClaw's MCP client configuration (outside the WASM tool sandbox) and install this skill into IronClaw's local skill directory or `ironhub`:

```toml
[mcp.servers.superaligned]
transport = "http"
url = "http://127.0.0.1:8787/mcp"
```

### Nanobot

Add Superaligned under `tools.mcpServers` in Nanobot's JSON configuration:

```json
{
  "tools": {
    "mcpServers": {
      "superaligned": {
        "url": "http://127.0.0.1:8787/mcp"
      }
    }
  }
}
```

### OpenHands

Add Superaligned to OpenHands `settings.json` MCP configuration.

### Generic CLI Agents

Any agent with shell access can call the `superaligned` CLI directly without MCP: use `remember`, `memory`, `entity`, and `config` for structured operations without hand-crafting raw JSON, or `graph` for low-level graph batches:

```bash
superaligned recall "How do we deploy services?" --workspace backend
superaligned remember "Deploy services with zero-downtime rolling updates." --type procedure --about service:api --workspace backend
superaligned memory list --about service:api --limit 10
superaligned memory correct mem-1 "Deploy services with blue-green cutovers."
superaligned entity add project backend --attr owner=platform
superaligned config show
superaligned config enable curator --restart
superaligned graph stats
superaligned graph search lexical "rolling updates" --limit 5
superaligned graph traverse node-1 --max-hops 2
superaligned graph apply '[{"op":"write","content":"Deploy services with rolling updates.","category":"procedure"}]'
superaligned worker status
superaligned import openclaw
```

Worker retrieval, injection, and async curator settings live in `~/.superaligned/worker.toml` and can be toggled with `superaligned config show|enable|disable|set|reset`.

## Multi-Graph Workflow

Isolate projects, teams, or environments in separate named graphs. Each graph has its own schema of node and edge types, revision counter, and token scopes.

Graph selection precedence:

1. Explicit `--graph <name>` flag or tool `graph` parameter
2. `SUPERALIGNED_GRAPH` environment variable
3. `~/.superaligned/graph` file (managed by `superaligned graph use`)
4. `default`

Common multi-graph commands:

```bash
superaligned graph list
superaligned graph create ops --use
superaligned graph use ops
superaligned graph current
superaligned graph stats
```

## Schema Profiles

When creating a graph (`graph_create` or `superaligned graph create`), select a schema profile:

- `default`: bundled schema with 10 memory categories (`fact`, `decision`, `preference`, `commitment`, `relationship`, `principle`, `moment`, `skill`, `procedure`, `correction`), 7 entity prefixes (`person`, `project`, `company`, `agent`, `tool`, `topic`, `resource`), 2 auxiliary node types (`turn`, `alias`), and 10 edge types (`about`, `co_occurs`, `supports`, `contradicts`, `elaborates`, `corrects`, `relation`, `source`, `part_of`, `depends_on`).
- `none`: schema-free graph accepting arbitrary node and edge types.
- `metamodel`: schema-authoring graph used to define and version custom schemas.
- Pinned schema (`{"graph": "<name>", "revision": <n>}`): binds a graph to a specific revision of another schema graph.

Inspect, bind, or update a graph's schema at runtime:

- `schema_get` / `superaligned graph schema get`
- `schema_bind` / `superaligned graph schema bind`
- `schema_import` / `superaligned graph schema import`

## Concrete Recall and Write Rules

### When to Recall

1. Call `recall` (or `superaligned recall "<question>"`) before answering questions about past architectural decisions, user preferences, deployment details, project history, or prior commitments.
2. Scope recall with `workspace` (`--workspace <ws>`). By default `strictWorkspace` is `true` (excluding memories scoped to other workspaces while keeping global memories); pass `strictWorkspace: false` (`--strict-workspace=false`) to fall back to a soft same-workspace ranking boost when searching across projects.
3. Tune the minimum relevance threshold with `minRelevance` (`--min-relevance <0..1>`, default `0.42`; pass `0` to disable threshold filtering when you want broader recall), and pass `includeArchived: true` (`--include-archived`) only when inspecting retired or archived memories.
4. Call `graph_stats` (or `superaligned graph stats`) for an overview of live node and edge counts grouped by type.
5. Call `search` when you have exact entity names, identifiers, repository names, or error strings.
6. Call `list` (with `about`, `workspace`, `type`, `where`, or `kind: "edges"`) for structured filtering and `get` to inspect a single node or edge by id.
7. Call `neighbors` from a node id or seed list returned by recall or search to inspect connected entities and `supports`, `contradicts`, or `corrects` edges.
8. Pass `as_of` or `revision` when auditing what was believed at an earlier point in time.

### When and How to Write

1. Persist durable knowledge with `remember` (or from the CLI via `superaligned remember`, `superaligned memory`, `superaligned entity`): architectural decisions, explicit user preferences, recurring procedures, factual corrections, and project commitments.
2. Always search (`search` or `recall`) before writing so you link to existing nodes or update outdated facts instead of creating duplicates.
3. Use `update`, `link`, `retract`, `entity_create`, and `entity_close` for single-step mutations, or `batch` for atomic multi-operation writes with `if_absent_by_hash`, `supersede_by_key`, `$ref_id` cross-references, and `idempotency_key` for safe retries. Use `supersede_by_key` only for attributes that hold one current value: it retires every older memory with the same entity, workspace, and exact attribute keys, whatever its value. For attributes that hold several values, add one with a plain write and replace or remove one by memory id with `correct` or `retract`.
4. Use `correct` (or `superaligned memory correct <old_id> <new_content>`) when superseding previously stored facts so the replacement memory, `corrects` edge, and retraction happen atomically and bitemporal history stays auditable.
5. Never write secrets, API keys, bearer tokens, passwords, raw stack dumps, or transient small talk to any graph.
