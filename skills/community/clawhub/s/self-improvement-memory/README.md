<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/banner-dark.jpg">
  <img alt="self-improvement memory: remember what you tried, why, and whether it worked. A memory card for problem P-003, a nightly deploy that fails again, lists three attempts: a retry rejected, a pinned dependency that fixed it, and an upstream fix still waiting for proof." src="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/banner-light.jpg">
</picture>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT-0" src="https://img.shields.io/badge/license-MIT--0-1F5AA6?style=flat-square"></a>
  <a href="https://github.com/Ricardodpalmeida/self-improvement-memory/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/Ricardodpalmeida/self-improvement-memory?style=flat-square&amp;color=1F5AA6"></a>
  <a href="https://github.com/Ricardodpalmeida/self-improvement-memory/actions/workflows/check.yml"><img alt="Check skill CI" src="https://github.com/Ricardodpalmeida/self-improvement-memory/actions/workflows/check.yml/badge.svg?branch=main"></a>
  <img alt="Agent Skill" src="https://img.shields.io/badge/Agent%20Skill-SKILL.md-18191B?style=flat-square">
  <img alt="Works with Claude Code, Codex, GitHub Copilot and OpenClaw" src="https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Copilot%20%C2%B7%20OpenClaw-6B7280?style=flat-square">
  <a href="https://clawhub.ai/ricardodpalmeida/skills/self-improvement-memory"><img alt="On ClawHub" src="https://img.shields.io/badge/ClawHub-self--improvement--memory-6B7280?style=flat-square"></a>
  <img alt="Plain Markdown, no database" src="https://img.shields.io/badge/storage-plain%20Markdown-6B7280?style=flat-square">
</p>

[Explore the project page](https://ricardodpalmeida.github.io/self-improvement-memory/) · [Memory templates](references/templates.md) · [Release history](CHANGELOG.md)

Agents and the people who maintain them fix the same problems more than once. The fix lands in a config file, a prompt or a skill, and the reason behind it is gone by the next session. **Self-Improvement Memory (SIM)** is an Agent Skill that keeps that reason. Each recurring problem gets one Markdown note with every attempt: what changed, why, what it was expected to fix, written before the test, and what actually happened. An index lists every note, so the next session reads one file, searches the notes and skips the directions that already failed.

It works with any agent that reads Agent Skills, and with any setup an agent maintains: a coding project, a CI pipeline, a bot or a self-hosted multi-agent platform. The memory is plain Markdown in a folder, so it needs no database, no server and no vendor.

## Where the idea comes from

This skill is an independent implementation of the idea in *Self-Improvement Memory Enables Continual Recursive Self-Improvement* ([Yu et al., 2026, arXiv:2611.18856](https://arxiv.org/abs/2611.18856)). It is not affiliated with or endorsed by the authors or their employers. In the paper, harness optimizers that carried a record of each problem, the edits tried and their predicted and observed outcomes finished higher than optimizers that kept only the evolved harness, in all ten benchmark and model transitions the authors tested, and by 2.36 points on average across ten paired coding runs (p = 0.003). Keeping only the diagnosis, without the attempts and outcomes, gave mixed results: the evidence is what helps.

This skill applies that record to everyday agent maintenance and stores it the simple way: append-only plain text, read on demand with search, never loaded whole into the prompt ([GrepMem, Yang et al., 2026](https://arxiv.org/abs/2611.25123)).

## How it works

1. **Before a change** the agent reads `index.md` and searches the notes for the symptom. If a note fits, it reads the attempts as evidence, not orders, and weighs each by how close its agent, model and version are. A direction that already failed is retried only with new evidence. Before removing a rule, it reads why the rule was added.
2. **Before the test** it appends the attempt with what it changes, why and what it predicts, written as checks that can pass or fail.
3. **After validation** it sorts each check into fixed, missed or still open, with evidence from outside the change (a test, a real run, a log or a person, never the agent's own word), and updates the note's line in the index in the same change.

See the [example memory folder](examples/sim/) for a resolved problem and an open prediction.

Notes are append only. A replaced fix stays in the note, so the next reader sees what was tried and why it went. `scripts/check_sim.py` checks, read-only, that the index and the notes agree and lists the predictions still open.

An invented example attempt:

```markdown
## Attempt 2026-11-20 pin the image library
- **Who:** coding agent session in the web-app repo; build image 3.2
- **What:** pinned the image library to 2.4.1 in requirements.txt
- **Why:** 2.5.0 dropped a codec the thumbnail step loads at import time, so the nightly deploy fails before any test runs; a retry cannot help
- **Predicted:** the nightly deploy passes; the thumbnail tests pass
- **Observed:** nightly run 812 green; thumbnail tests 14/14
- **Fixed:** nightly deploy passes; thumbnail tests pass
- **Missed:** none
- **Open:** none
- **Kept:** yes
```

## Does it help?

A first paired benchmark ran six recurring problems from a real installation of seven agents through four models, with and without the memory, graded blind against the fix that finally worked:

| | Without memory | With memory |
| --- | --- | --- |
| Reached the working fix, no known trap | 17 of 24 | 22 of 24 |
| Gave a concrete verification step | 20 of 24 | 24 of 24 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/benchmark-dark.svg">
  <img width="560" alt="Round 1: 17 of 24 successful diagnoses without memory, 22 of 24 with memory. Paired results for all six cases, including ties." src="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/benchmark-light.svg">
</picture>

The gain is largest where the cause was recorded only in the memory, and for the smallest model. Where an earlier report already held the fix, both conditions found it.

A second round with two large models from another vendor gave 8 of 12 without the memory and 10 of 12 with it. Again, all of the gain came from the case whose cause was recorded only in the memory. Method, per-case results and limits are in [BENCHMARK.md](BENCHMARK.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/benchmark-round2-dark.svg">
  <img width="480" alt="Round 2: 8 of 12 successful diagnoses without memory, 10 of 12 with memory. Paired results for all six cases, including ties." src="https://raw.githubusercontent.com/Ricardodpalmeida/self-improvement-memory/main/.github/assets/benchmark-round2-light.svg">
</picture>

## Install

The skill is a standard Agent Skill: a folder with a `SKILL.md`. Put it in your agent's skills folder under the skill's name.

| Agent | Install |
| --- | --- |
| Claude Code | `git clone https://github.com/Ricardodpalmeida/self-improvement-memory ~/.claude/skills/self-improvement-memory` |
| Codex | clone into `~/.codex/skills/self-improvement-memory` |
| GitHub Copilot | clone into `~/.copilot/skills/self-improvement-memory` |
| OpenClaw | `openclaw skills install @ricardodpalmeida/self-improvement-memory --global` (from [ClawHub](https://clawhub.ai/ricardodpalmeida/skills/self-improvement-memory)) |

For an agent without skill support, clone the folder anywhere and add one line to its instruction file (`AGENTS.md`, `CLAUDE.md` or similar): *before changing this setup and after validating a change, follow `<path>/SKILL.md`*.

By default the memory lives in `.sim/` at the root of the project being maintained. When several agents on one machine maintain the same setup, they share one folder, for example `~/.openclaw/sim/` on OpenClaw. Name another folder in your agents' instructions to move it.

## What is inside

```
SKILL.md                   when to use the memory and the before and after steps
references/templates.md    templates, closure and shared-write guidance
scripts/check_sim.py       read-only identity/index consistency check
examples/                  invented notes and local HTTP evidence fixture
tests/                     developer-only regressions and equal-information case
docs/                      project page and historical benchmark assets
CITATION.cff               citation metadata
BENCHMARK.md               method and results of the first benchmark
CHANGELOG.md               release notes
```

The memory holds descriptions of changes and links to evidence, never logs, secrets or personal data.

## Development checks

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`, `python3 scripts/check_sim.py examples/sim` and `python3 examples/reproduce_search_case.py`. Tests use synthetic temporary folders and remove them on exit. See [tests/README.md](tests/README.md) for the equal-information case and checker limits. No extra runtime dependencies are needed; CI uses PyYAML only to validate skill metadata.

## License

[MIT-0](LICENSE). Use, share, modify and redistribute it, including commercially, without an attribution requirement. The same license applies on ClawHub.

## Author

**Ricardo Pacheco Almeida**, Senior AI Tech Lead and Architect and PhD student researching enterprise and solution architectures for generative AI, including multi-agent structures.

[Website](https://me.ricbits.cc/en/) · [LinkedIn](https://www.linkedin.com/in/ricardodpa/) · [GitHub](https://github.com/Ricardodpalmeida) · [ClawHub](https://clawhub.ai/ricardodpalmeida)

More skills by the same author:

| Skill | What it does |
|---|---|
| [data-storycraft](https://github.com/Ricardodpalmeida/data-storycraft-skill) | Turn analysis into charts, slides and reports that make the point |
| [Whetstone](https://github.com/Ricardodpalmeida/whetstone) | Scale your coding agent's engineering care to the risk of each change |
| [Excalidraw Diagrams](https://github.com/Ricardodpalmeida/openclaw-excalidraw-diagrams) | Draw clean, hand-drawn Excalidraw diagrams for Obsidian or excalidraw.com |
| [Book Capture for Obsidian](https://github.com/Ricardodpalmeida/book-capture-obsidian-skill) | Turn photos, ISBNs or Goodreads exports into Obsidian book notes |
| [Microsoft Learn MCP](https://github.com/Ricardodpalmeida/openclaw-mslearn-mcp) | Ground Microsoft answers in current Learn docs and code samples |
| [Multi-cloud Docs](https://github.com/Ricardodpalmeida/multicloud-docs) | Ground cloud and AI platform answers in each vendor's own current docs |
| [LadybugDB openCypher](https://clawhub.ai/ricardodpalmeida/skills/ladybug-opencypher-updated) | Work with LadybugDB property graphs using openCypher and Python |
