# OpenCode: Instructions, Skills & Custom Commands

Parent: [opencode.md](../opencode.md)

## Instructions & Skills

- **Instructions**: Project `AGENTS.md` and User `~/.config/opencode/AGENTS.md`; `opencode.json` / `.opencode/opencode.json` can also declare `"instructions": ["AGENTS.md", "docs/*.md"]` globs. (V2 discovers `AGENTS.md` rather than falling back to `CLAUDE.md`.)
- **Skills**: Project `.opencode/skills/<id>/SKILL.md` (and `.claude/skills`, `.agents/skills`), Global `~/.config/opencode/skills/<id>/SKILL.md` (and `~/.claude/skills`, `~/.agents/skills`). V2 merges extra skill paths and URLs into one ordered `skills` array (vs V1 `skills.paths` / `skills.urls`).
- **V2 Skill ID trap**: In V2, Skill IDs come from **case-sensitive directory names**, `@skill-id` invocation, `metadata.opencode/autoinvoke` / `disable-model-invocation`, and ordered `permissions` rules (last matching rule wins) — never silently rename directories from `name` frontmatter alone or enable autoinvoke implicitly.

## Custom Slash Commands

- Project: `.opencode/commands/<name>.md`; Global: `~/.config/opencode/commands/<name>.md` (can also be declared in `opencode.json`).
- Supports `$ARGUMENTS`, positional `$1`/`$2`, and dynamic shell execution `` !`git diff` `` — always review/park shell-evaluated blocks across targets!

Official sources: [skills](https://opencode.ai/docs/skills/) · [commands](https://opencode.ai/docs/commands/) · [migrate v1](https://opencode.ai/docs/migrate-v1/)
