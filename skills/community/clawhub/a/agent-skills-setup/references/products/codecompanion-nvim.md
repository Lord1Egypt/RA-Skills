# codecompanion-nvim

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**CodeCompanion.nvim** · Evidence: `documented-subset` · Runtime: `not-run`.

- **Candidate paths & `.mdc` scope trap**: At `v20.6.0`, default rules load `AGENTS.md`/`AGENT.md`/`.agents/AGENTS.md`/`~/.agents/AGENTS.md`, `CLAUDE.md`/`~/.claude/CLAUDE.md`, `.cursorrules`, and configured rule groups (no standalone MCP JSON file; MCP is configured under `mcp.servers` with Stdio transport per official MCP docs). Skills (`SKILL.md`) scan `~/.config/codecompanion/skills`, `.codecompanion/skills`, `~/.agents/skills`, `.agents/skills`, `~/.claude/skills`, and `.claude/skills`. Adding `.cursor/rules/**/*.mdc` to an autoload rule group **ignores Cursor `globs`/`alwaysApply`**, silently making scoped rules unconditional — park or bind scoped rules explicitly, and never execute Lua callbacks during transfer.

Official sources: [1](https://codecompanion.olimorris.dev/guides/sharing-rules-and-skills) · [2](https://codecompanion.olimorris.dev/configuration/mcp)
