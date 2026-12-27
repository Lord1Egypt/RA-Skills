# icm-agent-memory canonical agent rules

This file is the single source of truth for icm project rules. Other agent files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/icm-agent-memory.mdc`, `SKILL.md`) point to this file.

## Commands

Use the `icm` Go binary. It walks up from the current folder to the folder containing `icm/`.

```bash
icm init --harness auto
```

Set up a new repo. This creates ICM folders, rule files, and the lessons file without overwriting existing files.

```bash
icm session                                         # start of session: detect harness, show rules and lessons
icm recall                                          # load earlier lessons
icm mcp                                             # optional local MCP server on stdin/stdout (no network)
icm guide                                           # run the ICM workflow
icm remember "lesson text" 05-reflection            # save a lesson
icm remember --pin "lesson text" 05-reflection     # save a critical lesson
icm clean                                           # remove stale artifacts
icm status                                          # show setup state
icm doctor                                          # check guardrails
icm detect                                          # print detected harness
icm connect [claude|cursor|codex|gemini|agents]     # connect a harness
icm graph update .                                  # build graph.json, GRAPH_REPORT.md, graph.html
icm graph query "question"                          # search the graph with a token budget
icm graph path <from> <to>                          # shortest graph path
icm graph explain <symbol>                          # inspect one symbol and its edges
icm graph export html                               # interactive visualization
icm hook install                                    # optional git post-commit cleanup
```

## Guardrails

1. **Plain files are the source of truth.** Lessons live in `graphify-out/memory/LESSONS.md`. Stage context lives in `icm/*/CONTEXT.md`. The graph lives in `graphify-out/graph.json`. Do not add a database. Core commands must not require MCP; `icm mcp` is an optional local stdio server only.
2. **Recall first.** Run `icm session` or `icm recall` before starting work.
3. **Save after each stage.** Run `icm remember "text" <stage>` after finishing an ICM stage, or `icm remember --pin "text" <stage>` for critical lessons. Automatic capture saves only commit-message lines matching `memory.patterns` in `icm/auto.json`.
4. **Cleanup is limited.** `clean`, `guide`, and `auto run` remove only paths selected by `cleanup.patterns` in `icm/auto.json` (defaults: `__pycache__`, `*.pyc`, `*.pyo`, `*.bak`, `.DS_Store`), plus empty directories when `remove_empty_dirs` is true. `cleanup.enabled: false` skips cleanup in all three. They never touch `.git`. They refuse `/`, the Windows root, and the home directory.
5. **Do not delete source-of-truth files.** Never delete `icm/`, `graphify-out/memory/LESSONS.md`, `graphify-out/graph.json`, `SKILL.md`, or any tracked file.
6. **Project files only.** Do not edit shell profiles (`~/.bashrc`, `~/.zshrc`, PowerShell profiles) or global agent config. Only `connect claude` copies `SKILL.md` to `~/.claude/skills/icm-guide/` when requested.
7. **Local-first.** Core commands need no network, API key, or external graph tool. `icm graph clone` uses git only when you run it explicitly. Do not install anything without user consent.
8. **Report real results.** Only say a lesson was saved, cleanup ran, or a graph was built when the command exited 0.

## ICM stages

- `icm/01-problem/CONTEXT.md` - problem, goal, constraints
- `icm/02-planning/CONTEXT.md` - approach, steps, trade-offs
- `icm/03-implementation/CONTEXT.md` - code structure and decisions
- `icm/04-testing/CONTEXT.md` - test strategy and verification
- `icm/05-reflection/CONTEXT.md` - what worked, improvements, lessons learned

## Design limits and current behavior

These limits are documented truthfully. The implementation addresses them as follows.

1. **Lesson retention uses importance scoring, not pure FIFO.** Trimming keeps the first two header lines plus the highest-scoring lesson lines. The score is local and deterministic: `[pinned]` adds 1000, and each distinct important phrase adds 10. Equal scores keep newer lessons. Selected lessons stay in original order. Use `icm remember --pin` for critical lessons.
2. **No semantic importance scoring exists.** Scoring uses only local phrase rules. There is no model, embedding, or LLM call.
3. **Manual saves and guide take the same lesson lock.** All lesson writers serialize through `graphify-out/memory/LESSONS.lock`, including `icm remember`, `icm guide`, `icm auto run`, and `icm init` placeholder creation.
4. **No single audit entry can exceed 256 KiB.** Audit JSON lines are compacted to fit 256 KiB by truncating strings and dropping tail items. The entry is marked `truncated` when compaction occurs.
5. **`--deep` works; `--force` is unsupported.** `--deep` raises the file size limit to 16 MiB and the generic call cap to 1000 per file. `--force` is not supported and exits 2.

6. **Lesson staleness via `decay_days`.** Set `decay_days` in `icm/auto.json` (default 0 = no decay). Lessons older than `decay_days` that are not pinned get a lower effective score during trimming, so they drop first. Use `icm remember --pin` to keep critical lessons forever.
7. **`icm clean` honors `cleanup.enabled`.** `icm clean`, `icm guide`, and `icm auto run` all honor `cleanup.enabled`. When it is false, cleanup is skipped.

## Files

- `AGENTS.md` - points to this file
- `CLAUDE.md` - Claude Code entry point
- `GEMINI.md` - Gemini CLI entry point
- `.cursor/rules/icm-agent-memory.mdc` - Cursor rule
- `SKILL.md` - skill format and details
- `HARNESSES.md` - setup steps for each harness
- `icm/01-problem` ... `icm/05-reflection` - stage context
- `graphify-out/graph.json` - built-in Go graph output (generated)
- `graphify-out/graph.html` - self-contained graph visualization (generated)
- `graphify-out/memory/LESSONS.md` - saved lessons