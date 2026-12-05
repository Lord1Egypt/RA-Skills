# Changelog

## 1.3.0 (2026-12-04)

- Preserve escaped literal pipes in index free-text cells and accept terminal `.`, `!` or `?` on explicit closure markers without accepting arbitrary prose or missing observations.
- Harden the read-only checker for duplicate rows/IDs, filename/status mismatches, exact frontmatter boundaries and unreadable or invalid UTF-8 data. Compare index open/pending presence without requiring identical wording.
- Keep missing, empty or pending observations unresolved, including superseded attempts. Accept explicit closed dispositions and preserve older notes with omitted auxiliary fields.
- Add shared-write coordination guidance, tool-agnostic search and clearer checker limits.
- Add stdlib regressions and a developer-only equal-information/write-read case; historical benchmark artifacts remain unchanged.

## 1.2.3 (2026-12-01)

- Documentation only: Add direct README links to memory templates and release history. Update citation release metadata. Agent instructions, code, operational references, tests, templates, dependencies and configuration are unchanged.

## 1.2.2

- `allowed-tools` now lists every tool the workflow uses: `Read Grep Glob` to search the memory, `Edit Write` to add notes, attempts and index lines, and `Bash(python3:*)` for `scripts/check_sim.py`. 1.2.1 listed only the read tools, which the registry audit flagged as a mismatch.
- No change to the workflow, the scope rule, the templates or the script.

## 1.2.1

- Declare the tool scope in `SKILL.md` (`allowed-tools: Read Grep Glob`) and state what the skill touches: it reads the memory folder and appends to its notes and index, and its script only reads. Answers the ClawHub audit finding on undeclared tool scope.
- No change to the workflow, the templates or the script.

## 1.2.0

- Works with any agent: the memory defaults to `.sim/` at the root of the project being maintained, and agents that share one machine share one folder in that setup's home (for example `~/.openclaw/sim/` on OpenClaw, as before).
- The description and triggers name CI, deploy and prompt changes next to bots and scheduled runs.
- README: install for Claude Code, Codex, GitHub Copilot and OpenClaw side by side, plus a one-line route for agents without skill support; a generic example replaces the platform-specific one.
- Memory workflow, templates and `scripts/check_sim.py` unchanged; notes written with 1.0.x and 1.1.x stay valid.

## 1.1.0

- Each attempt now sorts its predicted checks into **Fixed**, **Missed** and **Open**, and records passed/total when a test ran. **Who** also names the machine or project. Notes written before 1.1.0 stay valid.
- **Observed** must come from a check outside the change: a test, a real run, a log or a person. An agent saying that its own change works does not count.
- Weigh past attempts by how close their agent, model and version are to yours, and re-check an old fix after an upgrade, a model change or a move.
- Retry a direction that already failed only with new evidence, and name it.
- **Why** records how the component actually behaves, not only what changed, so the note also helps when the next problem shows a different symptom.
- Before removing or reverting a rule, read the **Why** of the attempt that added it.
- The index gets an **Open predictions** column, so open checks on a component are seen when someone works on it.
- New `scripts/check_sim.py`: a read-only check that the index and the notes agree and that lists pending or open attempts. Standard library only.
- Note and index templates moved to `references/templates.md`, read only when a note is created; `SKILL.md` stays short.
- First benchmark, in two rounds with models from two vendors: see [BENCHMARK.md](BENCHMARK.md).

## 1.0.1

- Add ClawHub discovery topics: agent-memory, self-improvement, harness-engineering and agent-skills; classify the skill under agents, knowledge and operations.
- Name the source paper in the public summary and add its full title and arXiv link near the top of SKILL.md, which ClawHub displays on the public page.
- Documentation and catalog metadata only; memory workflow unchanged.

## 1.0.0

- Initial release: a plain-text Self-Improvement Memory of fixes for recurring agent problems, one note per problem with every attempt, its rationale, its prediction and its observed outcome, plus an index kept in step.
- Checked 2026-11-28 on OpenClaw 2026.11.10 across seven agents: a test turn asked about a silent Telegram bot found the skill through skill search, read the index and cited the one matching note.
