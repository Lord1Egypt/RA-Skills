---
name: icm-guide
description: Portable agent memory, local code graph, and safe cleanup for coding agents. Use when a repository uses ICM stage folders, or when the agent needs to recall or save project lessons, build or query the local graph, or clean stale artifacts.
---

# icm-guide

Agent skill for plain-file memory, stage context, built-in knowledge graph, and safe cleanup. Works with any coding agent that can read files or run commands.

Follow `ICM_RULES.md` for the canonical commands, guardrails, and design limits.

## What it does

- Reads numbered ICM folders (`01-problem` through `05-reflection`)
- Reads `CONTEXT.md` in each folder for role and context
- Saves lessons to `graphify-out/memory/LESSONS.md` after each stage
- Recalls earlier lessons at session start
- Builds a local knowledge graph from code, docs, notes, and lessons with `icm graph update`
- Explores the graph with query, path, explain, affected, god-nodes, and interactive HTML visualization
- Exports the graph to HTML, SVG, GraphML, Cypher, wiki, and Obsidian formats
- Removes artifacts selected by `cleanup.patterns` in `icm/auto.json` (defaults: `__pycache__`, `*.pyc`, `*.pyo`, `*.bak`, `.DS_Store`), plus empty directories, safely
- Provides a `/icm-guide` slash command in harnesses that support skills

## Compatible agents

| Harness | Rule file it reads | Also available |
|---------|--------------------|----------------|
| Claude Code | `CLAUDE.md` | Skill copied to `~/.claude/skills/icm-guide/SKILL.md` by `icm connect claude` |
| Cursor | `.cursor/rules/icm-agent-memory.mdc`, `AGENTS.md` | Commands in terminal |
| Codex | `AGENTS.md` | Commands in terminal |
| Gemini CLI | `GEMINI.md` | Commands in terminal |
| Any other harness | `AGENTS.md` | Commands or pasted instructions |

No database, API key, or network access is needed. `icm mcp` is an optional local stdio MCP server.

## Commands

Use the self-contained `icm` Go binary.

```bash
icm init --harness auto                         # set up a repo
icm session                                     # detect harness, show rules and lessons
icm detect                                      # print detected harness
icm connect [harness]                           # connect to claude, cursor, codex, gemini, agents, or auto
icm recall                                      # load earlier lessons
icm guide                                       # full ICM workflow
icm remember "lesson text" 05-reflection        # save a lesson (add --pin for high retention)
icm clean                                       # stale artifact cleanup
icm status                                      # show setup state
icm doctor                                      # check guardrails
icm graph update .                              # build graph.json, GRAPH_REPORT.md, graph.html
icm graph query "question"                      # traverse the graph
icm graph path <from> <to>                      # shortest path between symbols
icm graph explain <symbol>                      # inspect one symbol
icm graph affected <symbol>                     # find dependents
icm graph export html                           # interactive graph view
icm hook install                                # optional git post-commit cleanup
icm hook uninstall                              # remove the managed hook
```

The binary has no runtime dependencies and works on macOS, Linux, and Windows. Install it from GitHub Releases, with `go install github.com/Akashdeep-Patra/icm-agent-memory/cmd/icm@latest`, or with `make build` from a clone.

## Guardrails

- **Plain files only**: `graphify-out/memory/LESSONS.md` and `icm/*/CONTEXT.md` are the source of truth. The graph is written to `graphify-out/graph.json`.
- **Safe cleanup**: `clean` removes only generated artifacts and empty directories inside the repo. It skips `.git` and refuses `/`, the home directory, missing paths, and non-directories.
- **No clobber**: `init`/`connect` never overwrite existing files; `hook install` refuses to overwrite a post-commit hook not managed by this repo.
- **No global edits**: binary never edits shell profiles or global agent config. Only `connect claude` copies `SKILL.md` into `~/.claude/skills/icm-guide/`.
- **No network or keys**: the graph engine is built into the binary and runs locally.
- **No false claims**: a lesson is saved, cleanup ran, or a graph was built only when the command exits 0.

## Usage

```bash
/icm-guide              # if your harness has slash commands and the skill is installed
icm guide               # works with any harness
```

The agent will:

1. Read ICM folders in order
2. Read `CONTEXT.md` for the current step
3. Refresh and query the built-in graph when useful
4. Save learnings after each stage with `remember`
5. Clean stale files and temp artifacts with `clean`

## Lesson memory

Lessons are appended to `graphify-out/memory/LESSONS.md`:

```text
# Lessons Learned

- [2026-12-16 10:30:00] [01-problem] Goal and constraints are clear
```

Behavior:

- Empty text is rejected.
- Newlines in text or stage are replaced with spaces.
- Manual `icm remember` skips only an identical formatted line (same timestamp, stage, and text). Automatic capture skips any existing lesson text regardless of timestamp or stage.
- The file keeps its two header lines and is capped by `memory.max_lines` in `icm/auto.json` (default 100 total lines). When trimming, it keeps the highest local rule scores first: `[pinned]` adds 1000, each distinct important phrase adds 10, and equal scores keep newer lessons. Selected lessons stay in order.
- `icm remember --pin` adds `[pinned]` to a lesson.
- Manual saves, the guide, automatic runs, and `icm init` placeholder creation serialize lesson writes with `graphify-out/memory/LESSONS.lock`.
- Automatic capture saves only commit-message lines matching `memory.patterns`; it does not use a semantic model or rewrite stage docs.
- The first save creates the file if missing.
- Later sessions recall lessons from this file automatically.

**Trigger points:**

- **Guided workflow**: `icm guide` saves lessons and runs cleanup unless `cleanup.enabled` is false
- **Manual save**: `icm remember [--pin] "lesson text" [stage]`

## Built-in graph engine

`icm graph update` scans the repository locally and writes:

- `graphify-out/graph.json` - nodes and edges with kinds, files, lines, communities, and confidence labels
- `graphify-out/GRAPH_REPORT.md` - god nodes, communities, relation counts, and rationale notes
- `graphify-out/graph.html` - self-contained interactive visualization

Set `ICM_SKIP_GRAPH=1` to skip the automatic `graph.json` refresh after `icm remember`, `icm guide`, or `icm auto run`. The refresh writes only `graph.json`, not the report or HTML.

Graph commands cover extraction, querying, clustering, impacts, exports, work memory, merging, and multiple-repository graphs. See `icm graph help` for the complete list.

## Cleanup

Removes artifacts during normal workflow:

**Triggers:**

- After `icm guide`
- Optional git `post-commit` hook via `icm hook install`
- Manual `icm clean`

**Selects from config:**

- `cleanup.patterns` in `icm/auto.json` for both `icm clean` and `icm auto run`
- `cleanup.enabled: false` skips `icm clean`, the guide's cleanup step, and automatic cleanup
- Defaults when config is missing or `patterns` is empty: `__pycache__`, `*.pyc`, `*.pyo`, `*.bak`, `.DS_Store`
- Patterns match file or directory names; a matching directory is removed with its contents
- Empty directories are removed when `remove_empty_dirs` is true (default), independently of patterns
- `min_age_minutes`, `exclude`, and tracked-file protection also apply

Never removes `.git` or protected memory, audit, and lock paths. It skips tracked files when `git ls-files` works; inside a git repository, a failure to read the tracked-file list is reported and the command exits `1`.

## License

MIT License.
