<img src="assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

English | [简体中文](docs/README.zh-CN.md) | [繁體中文](docs/README.zh-TW.md) | [日本語](docs/README.ja.md) | [한국어](docs/README.ko.md) | [Español](docs/README.es.md) | [Français](docs/README.fr.md) | [Deutsch](docs/README.de.md) | [Português](docs/README.pt.md) | [Русский](docs/README.ru.md)

An agent skill for reviewing an iteration's code and refactoring it step by step.

By default, it checks the modules changed in the current iteration along with their direct callers and shared interfaces (or the entire repository when you ask). Before touching any file, it gives you a prioritized report with exact file paths and evidence. Once you choose what to fix, it applies changes one step at a time and rolls back only that step if a check fails.

## Workflow

1. **Phase 1: Scope & Read-Only Review**: Reads project rules and docs, defines the iteration scope, and skips build outputs, caches, and third-party code. Without editing any file, it checks six areas: code that drifted from rules, comments, or docs; structural issues like oversized multi-purpose files and circular imports; duplicated logic worth extracting into shared modules; dead code and leftovers; concurrency, data integrity, and security risks; and missing tests on critical paths.
2. **Phase 2: Prioritized Report & Approval**: Lists P0, P1, and P2 findings with global numbering, showing each item's exact location, cause, suggested fix, and risk. Items that need manual inspection go in a separate unnumbered section. It stops and waits for you to pick which items to fix (or wraps up directly when nothing needs fixing).
3. **Phase 3: Phased Refactoring & Verification**: After approval, it records pre-edit check results and applies your approved fixes in order (tests, then P0 fixes, then splits and decoupling, then cleanup and docs), loading [`references/phase3-refactoring.md`](references/phase3-refactoring.md) and [`references/stop-loss.md`](references/stop-loss.md) on demand. If a step introduces new failures, it rolls back only that step. When finished, it verifies each fixed issue is resolved with no new ones of the same kind, then re-runs lint, tests, and the build.

See [SKILL.md](SKILL.md) for the complete agent instructions.

## Quick start

Install for one project, or add `-g` to install globally using the [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill):

```sh
# Project scope
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# Global scope
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

After installation, try either prompt in a new session:

> Review the changes from this iteration for rule violations, heavy coupling, or duplicated code. Report only and do not edit files yet.

> Use iteration-review for a full-repo review and list P0/P1/P2 findings.

After reading the report, tell it which numbers to fix:

> Fix 1-3 and 5.

### Manual installation

Copy the entire `iteration-review` directory (`SKILL.md`, `references/`, and `LICENSE`) into a project-level or global skill directory supported by your client. The skill follows the [Agent Skills specification](https://agentskills.io/specification).

| Client | Project skill directory |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot in VS Code | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | `skills/iteration-review/` in the agent workspace |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

For other clients and global directories, see your client's documentation: [Client directory reference](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code skill locations](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## License

[MIT](LICENSE)
