# zcode

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Z.ai ZCode** · Evidence: `documented-subset` · Runtime: `not-run`.

- **Candidate paths & precedence trap**: Skills `.zcode/skills/<name>/SKILL.md`, `~/.zcode/skills/<name>/SKILL.md`, and `.agents/skills` (1024-char `description` cap; plugin skills must sit at `skills/<name>/SKILL.md`); Rules `AGENTS.md` (no standalone `.zcode/rules` path documented); Plugins `.zcode-plugin/plugin.json` preferred over `.claude-plugin/plugin.json`, `commands/*.md`, `hooks/hooks.json`; MCP `~/.zcode/cli/config.json` and `.zcode/config.json` (`mcp.servers`, `stdio`/`http`/`sse`).
- **Scope-level shadowing**: When `.zcode` defines servers, matching-scope `.agents/mcp.json` (`mcpServers`) is skipped rather than merged; workspace overrides user on duplicate names, and UI edits target `.zcode` while `.agents` entries are toggle-only.

Official sources: [1](https://zcode.z.ai/en/docs/skill) · [2](https://zcode.z.ai/en/docs/mcp-services) · [3](https://zcode.z.ai/en/docs/plugin)
