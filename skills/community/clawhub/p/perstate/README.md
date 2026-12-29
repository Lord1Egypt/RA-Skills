# Perstate — Permanent State for Your Agents and Yourself

> perstate = **per**sonality + **state**
>
> A git-native, knowledge-graph-based persistent state for personality and agents.

---

## Prerequisites

- **git** — all operations are based on git
- **SSH key** (recommended) — state contains private knowledge, SSH protocol is preferred
- **Standard shell environment** — the core commands use Bash and standard command-line tools; `perstate-view.sh` specifically uses `awk`, `find`, `sort`, `xargs`, and `base64`
- **For `/perstate view`** — a WebGL-capable browser with network access to `https://esm.sh`; the generated HTML opens directly via `file://` and imports pinned ESM dependencies at browser runtime

---

## Install

Install via skills CLI:

```bash
npx skills add graphwisdom/perstate
```

or install via ClawHub:

```bash
npm i -g clawhub
clawhub install @fanzhidongyzby/perstate
```

Or manually clone:

```bash
git clone git@github.com:graphwisdom/perstate.git ~/.agents/skills/perstate
```

ClawHub may install scripts without executable bits. The `/perstate` commands are unchanged; no `chmod` is needed. To run a script manually, use Bash from the installed skill directory, e.g. `bash scripts/perstate-info.sh --status`. From elsewhere, set `$SKILL_DIR` to the absolute directory containing `SKILL.md`.

---

## Quick Start

```bash
# 1. Initialize (first time requires repo URL, default branch main)
/perstate init git@github.com:<user>/<repo>.git + main

# 2. bind personality / agent-memory to branch main
/perstate switch main

# 3. Check status (default, no side effects)
/perstate

# 4. Save knowledge (scan conversation context, auto-extract insights)
/perstate save [text]

# 5. Recall memory
/perstate search <keyword>

# 6. Visualize
/perstate view

# 7. Fork branch (copy current memory into a new one)
/perstate fork agent-a

# 8. Prune stale data (preview then confirm)
/perstate prune 30d
```

---

## Design Philosophy

1. **State identity = repo + branch** — one repo isolates multiple agents' states via branches. `main` is the personal default. No need for separate repos per agent — branch IS identity, naturally isolated, mergeable for knowledge exchange.
2. **File system IS the graph** — entities are directories, relations are files. `ls` is graph query, `grep` is full-text search, `find` is reverse traversal. No graph database or persistent JSON graph/index is authoritative; transient indexes and the view payload are rebuildable caches/outputs. One fact, one file — single source of truth.
3. **Knowledge processing, not simple storage** — writes are dedup, disambiguate, merge. Each write queries the existing graph first, decides create vs. merge, preventing knowledge fragmentation. This is the fundamental difference between perstate and diary-style memory.
4. **Git as temporal engine** — `valid_until` for soft delete, `git log --follow` for provenance, `git diff` for change review. Time dimension delegated to git, no separate version management.
5. **No local application runtime for core commands** — the core path is shell + git and needs no Node/Python package, daemon, or graph database. `/perstate view` also generates HTML with standard local tools, but opening it requires a WebGL browser and network access to pinned ESM modules on esm.sh. All data remains markdown + YAML frontmatter: human-readable and git-friendly.
6. **Open schema** — YAML frontmatter evolves additively, new fields never break old data. Ontology is documentation, not enforcement — unknown fields preserved, not rejected.
7. **Lazy loading** — graph → entity → relation type → relation. Read only what you need, no full-graph loading.

---

## Branch Isolation

One repo hosts multiple agents' persistent states, each on its own branch:

```
<repo>.git
├── branch: main         ← personal personality & knowledge
├── branch: agent-a      ← agent-a's state
├── branch: agent-b      ← agent-b's state
└── branch: agent-c      ← agent-c's state
```

Branches never interfere. Share knowledge via fork / merge / cherry-pick.

### Concurrency & Worktree

Each branch gets its own worktree, managed automatically by `perstate-prepare.sh` and `perstate-init.sh`:

- **Different branches**: true parallel, each worktree independent, zero conflict.
- **Same branch**: git refuses a second worktree on the same branch (`already checked out`), enforcing serialization. Agent B waits for Agent A to release.
- **Crash recovery**: `git worktree prune` cleans stale worktrees, scripts auto-detect on each run.

Worktree directory convention:

```
~/.perstate/
  <repo-name>.git/                  ← bare repo (git object store, multi-repo coexist)
  worktrees/
    <repo-name>/
      <branch>/                      ← worktree (long-lived, prune cleans expired)
```

- **Remote repo**: `git clone --bare` to `~/.perstate/<repo-name>.git/`, worktree at `~/.perstate/worktrees/<repo-name>/<branch>/`. Auto `git push` after write, auto `git pull` before read. SSH recommended.
- **Local repo**: same `git clone --bare` from local path, origin points to local directory. push/pull via filesystem, instant. Auto `git init` if not a git repo.

---

## Config

Config lives on the local machine (`~/.perstate/config.yml`), not in the knowledge repo.

```yaml
default_repo: git@github.com:<user>/<repo>.git
default_branch: main
sessions:
  abc123:
    branch: agent-a
```

| Field | Purpose |
|-------|---------|
| `default_repo` | Global default repo, set at install time |
| `default_branch` | Global default branch, defaults to `main`, changeable via init `--branch` |
| `sessions` | Per-session branch binding, auto-managed |

- Worktree path not stored — discovered by convention: `~/.perstate/worktrees/<repo-name>/<branch>/`
- Bare repo path: `~/.perstate/<repo-name>.git/` (multi-repo coexist, switching doesn't clean)
- No `agent-id` field — identity IS `branch` (repo fixed to default_repo)

### Agent State Binding

Configure agents to skip confirmation via system prompt:

```
perstate repo: <repo-url>       # Only when config doesn't exist, skip init confirmation
perstate branch: <branch-name>  # Only when session unbound, skip binding confirmation
```

> **Local config takes priority**: if config exists, `perstate repo:` is ignored. If session is bound, `perstate branch:` is ignored. System prompt only applies on first-time setup, never overrides existing config.

### Config Read

```bash
DEFAULT_REPO=$(grep "^default_repo:" ~/.perstate/config.yml | sed 's/^[^:]*: *//')
DEFAULT_BRANCH=$(grep "^default_branch:" ~/.perstate/config.yml | sed 's/^[^:]*: *//')
SESSION_BRANCH=$(grep -A1 "^  <session-id>:" ~/.perstate/config.yml | grep "branch:" | sed 's/^[^:]*: *//')
```

---

## Scripts

All scripts are in the skill's `scripts/` directory.

| Script | Purpose | Key parameters |
|--------|---------|----------------|
| `perstate-init.sh` | Initialize or update config: env check → config write → repo clone → worktree creation → initial structure → commit & push | `[--repo <url>]` `[--branch <branch>]` `[--yes]` (first time requires --repo) |
| `perstate-prepare.sh` | Pre-write prep: session binding lookup → worktree create/reuse → pull latest → write session binding. Sync cache skips redundant fetch/pull within window. | `--session-id <id>` `[--repo <url>]` `[--branch <branch>]` `[--read]` `[--no-sync]` `[--force-sync]` `[--sync-window <sec>]` |
| `perstate-commit.sh` | Post-write commit: git add -A + commit + push (rebase-retry on non-fast-forward, sync cache marked on success) | `--message "<summary>"` `--session-id <id>` |
| `perstate-info.sh` | Status check (`--status`) or memory statistics (default): config, session, entity count, relation count, recent commits | `--status` `[--session-id <id>]` |
| `perstate-view.sh` | Generate a read-only, Sigma-only WebGL HTML graph. The local shell phase batches extraction; the `file://` page loads pinned Sigma/Graphology/ForceAtlas2 modules from esm.sh. Default render limits are 50,000 nodes / 250,000 edges. | `--session-id <id>` `[--output <path>]` `[--no-open]` `[--no-clusters]` |
| `perstate-search.sh` | Fast keyword/reverse/multi-hop search: `--read` mode skips network sync, batch grep scan, reverse lookup, N-hop traversal. | `--session-id <id>` `<keyword>` `[--limit N]` `[--reverse X]` `[--hop N]` `[--valid-only]` |
| `perstate-fork.sh` | Fork new branch from current and rebind | `--name <new-branch>` `--session-id <id>` |
| `perstate-switch.sh` | Switch current session's bound branch (in-place config edit, calls prepare to sync worktree) | `--name <branch>` `--session-id <id>` |
| `perstate-prune.sh` | Clean expired session bindings, worktrees, invalid branches, and orphan content index (preview then confirm) | `[<days>d]` `[--session-id <id>]` `[--execute]` |

### Sigma View Production Contract

```bash
bash scripts/perstate-view.sh --session-id <id> [--output <path>] [--no-open] [--no-clusters]
```

- **Sigma only**: the browser has no vis-network fallback. The generated `file://` page imports `sigma@3.0.3`, `sigma@3.0.3/rendering`, `graphology@0.25.4`, and (only when needed) `graphology-layout-forceatlas2@0.10.1` from `https://esm.sh` with `target=es2020`. It therefore needs network access to esm.sh and a WebGL-capable browser each time its module cache is cold.
- **Bounded rendering, full accounting**: defaults are 50,000 rendered nodes and 250,000 rendered edges. Override them with positive integers up to 2,147,483,647 in `PERSTATE_VIEW_MAX_NODES` and `PERSTATE_VIEW_MAX_EDGES`. Files are scanned in deterministic `LC_ALL=C` path order; all node frontmatter and all relation files are checked even when their full content is outside the rendered subset.
- **Partial and skipped semantics**: `skipped = scanned - rendered`. A relation is rendered only when both endpoints are in the rendered node subset and the edge limit has not been reached. Missing endpoints are counted as `dangling`; valid endpoints excluded by the node limit, plus edges beyond the edge limit, are counted as `limited`. `partial=true` means the node limit was exceeded or at least one edge was `limited`; dangling edges alone are skipped and reported but do not make the bounded valid graph partial.
- **Deterministic large-graph layout**: graphs with 2–10,000 nodes and at least one edge use tiered, fixed-iteration ForceAtlas2 from stable initial coordinates; trivial or edgeless graphs keep those stable coordinates. More than 10,000 nodes switch to a deterministic sunflower layout instead of running ForceAtlas2. Every path finishes with deterministic spatial-hash collision separation and reports overlaps using first-frame screen coordinates and radii (`stats.overlapPairs`), not subsequent zoom levels.
- **Dark clusters by default**: `/perstate view` needs no extra flag and is equivalent to `--clusters`. Colors identify inferred communities. Click a module in the legend to zoom in. Keep `scripts/perstate-view-clusters.js` with the generator when installing manually. Louvain runs on the rendered graph, ignoring direction and self-loops while counting parallel links. All directed edges remain available. The eight largest modules receive distinct colors; smaller modules and unassigned nodes use gray. Graphs above 10,000 nodes or outside 2–128 non-singleton communities use the standard layout while retaining night mode.
- **Appearance and zoom**: the theme button switches between light and dark without changing the layout. Pass `--no-clusters` to skip community detection and open the standard layout in light mode. In that layout, graphs above 180 nodes use a monochrome overview; zoom past 2× to reveal entity colors and the type legend.
- **Labels**: the overview favors well-connected nodes with space around them. Zoom in for more local names, hover to prioritize a node, or select it to focus on its neighborhood. Normal, hovered and selected names share a single collision pass. The preview retains full names. `stats.visibleLabels` reports the current label count, not the node count. Browser tests independently check the text bounds actually drawn.
- **Safe preview**: node and relation previews parse frontmatter and a small Markdown subset into DOM nodes using `textContent`; repository text is never injected as raw HTML. Click a relation to switch between parallel edges, or open a self-loop from its node preview. Headings, lists, paragraphs, and fenced code are supported; other markup remains text.
- **Observable loading and failure**: the page shows progress while decoding data, loading dependencies, laying out the graph, and starting Sigma. Data, dependency, layout, WebGL, timeout, and first-frame failures stay visible as stage-specific errors; they do not switch renderers. `window.__PERSTATE_VIEW__.ready` and read-only runtime stats support browser tests and diagnostics.
- **Opening behavior**: by default the script opens the generated HTML with `open` on macOS or `xdg-open` when available. `--no-open` generates the file without launching a browser, which is the mode for tests, CI, and shell-side benchmarks. Relative output paths resolve from the calling directory. If `--output` is omitted, a private random temporary `.html` path is used.

---

## Performance

The core commands are optimized around batched shell scans and transient indexes; the browser view has a separate generation/layout/render pipeline:

- **Sync cache** (`~/.perstate/.sync/`): skips redundant `git fetch` + `git pull` within a time window (60s write / 300s read). A `save` immediately followed by `search` makes zero network round trips.
- **Redundant fetch elimination**: `git pull` fetches internally; the standalone `git fetch` before it was removed.
- **Conditional worktree prune**: only runs when the worktree is missing/invalid, not on every call.
- **Batched extraction**: `perstate-view.sh` passes sorted paths to `scripts/perstate-view.awk`, which builds the node index once, streams relations, and skips bodies outside the rendered subset. Keep `perstate-view-labels.js` alongside these files when installing manually; the generator embeds it in the HTML.
- **Fast search script** (`perstate-search.sh`): `grep -RErIn` batch scan, `--read` mode, reverse lookup, and N-hop traversal.
- **Content index** (`perstate-index.sh`): transient cache of file contents that automatically rebuilds when git HEAD changes.
- **O(n) statistics**: `info.sh` computes valid/superseded counts in one scan rather than nested per-file searches.
- **Bounded view work**: the default 50k-node/250k-edge payload limits are an availability envelope, not a cross-machine latency SLA. ForceAtlas2 is capped by size tiers, graphs over 10k nodes use sunflower placement, and collision resolution uses spatial buckets instead of all-pairs comparison.

Treat view performance as two different measurements:

1. `tests/benchmark-perf.sh` records `view_sec` for local graph scanning and HTML generation with no browser. It does **not** include esm.sh download, JavaScript parsing, layout, WebGL upload, or first-frame rendering.
2. `tests/view-render-bench.mjs` measures end-to-end `file://` loading through `window.__PERSTATE_VIEW__.ready` in Playwright Chromium and reports total/layout p50 and p95 plus overlap counts. Browser, GPU, network, and ESM cache state affect the result, so this is a separate environment-specific measurement rather than a CI latency SLA.

---

## Testing & Benchmarks

```bash
# Shell correctness: search/reverse/multi-hop/info and inert Base64 payload fixtures
bash tests/test-correctness.sh
bash tests/test-clawhub-install.sh

# Browser success path, safe previews/interactions, and deterministic 2,208-node gate
npm ci
npm run install:view-browser
npm run test:view-smoke
npm run test:view-gate

# Shell-side synthetic benchmark; defaults to 100, 1000, and 5000 entities
bash tests/benchmark-perf.sh 100 1000

# Generate custom input, then measure the browser runtime separately
bash tests/gen-synthetic-graph.sh /tmp/my-graph 5000
bash scripts/perstate-view.sh --worktree /tmp/my-graph --session-id bench \
  --output /tmp/perstate-view.html --no-open
npm run bench:view -- /tmp/perstate-view.html --runs 3
```

The correctness suite's assertion count is intentionally not part of the public contract. Its shell fixtures cover payload integrity, UTF-8, injection text, `__proto__`, parallel edges, self-loops, and dangling-edge accounting; Playwright exercises the pinned Sigma-only `file://` runtime, safe previews, interactions, readiness/stats, and collision result. Node, Playwright, and its Chromium download are development/CI dependencies only—not local runtime dependencies of `/perstate view`.

GitHub Actions is narrower than “every push”: `.github/workflows/ci.yml` runs for pushes to `master` or `main` and pull requests targeting `master` or `main`; changes limited to `README*.md` and/or `LICENSE` are ignored. It checks shell and test-module syntax, runs the correctness suite, tests default clusters, small-graph interactions, error states, and the 2,208-node standard layout in Playwright Chromium over `file://`, and benchmarks 100/1,000-entity synthetic graphs. CI enforces search `< 10s`, local save `< 60s`, positive timings, full beacon recall, and rendered node count equal to the benchmark scale; it reports shell-side view timing but does not enforce a browser-render latency SLA.

---

The current design has natural extension points, no architecture change needed:

- **Open schema**: add entity types, relation types, frontmatter fields — write directly to `ontology.md`, no data migration
- **Extensible commands**: `/perstate` prefix system, `scripts/` directory can grow with new tools (e.g. `/perstate export`)
- **Standard storage**: git repo + markdown, any tool that reads git can consume the knowledge graph — graph visualization, full-text search, static site generation
- **Multi-agent collaboration**: branch isolation + fork copy + merge/cherry-pick sharing, no extra mechanism needed for inter-agent knowledge exchange

---

## Appendix: Shell Command Quick Reference

| Operation | Command |
|-----------|---------|
| List all entities | `ls entities/` |
| Entity detail | `cat entities/<id>/entity.md` |
| List out-relation types | `ls entities/<id>/` |
| List relations of a type | `ls entities/<id>/depends-on/` |
| Read a relation | `cat entities/<id>/depends-on/<to>.md` |
| Keyword search | `grep -rl "keyword" entities/` |
| Reverse lookup (→X) | `find entities/ -name "X.md"` |
| Recent changes | `ls -lt entities/<id>/` |
| Git history | `git log --follow entities/<id>/entity.md` |
| Valid relations only | `grep -rl "valid_until: null" entities/<id>/` |
| Create entity | `mkdir -p entities/<id>` + write entity.md |
| Create relation | `mkdir -p entities/<from>/<type>` + write `<to>.md` |
| Delete relation (hard) | `rm entities/<from>/<type>/<to>.md` |
| Delete entity | `rm -rf entities/<id>/` + `find entities/ -name "<id>.md" -delete` |
| Create worktree | `git worktree add <repo-dir>/<branch> <branch>` |
| Remove worktree | `git worktree remove <repo-dir>/<branch>` |
| Prune stale worktrees | `git worktree prune` |
| Commit & push | `bash "$SKILL_DIR/scripts/perstate-commit.sh" --message "..." --session-id <id>` |

---

## License

[Apache License 2.0](LICENSE)
