# forge

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**ForgeCode, not another Forge product** · Evidence: `version-sensitive` · Runtime: `not-run`.

Inventory `AGENTS.md`, `.forge/skills/<name>/SKILL.md`, commands, agents, MCP (`.mcp.json` / native MCP JSON; `patch-mcp` is unverified in primary docs and discovery-required), and config files (`~/forge/.forge.toml` and legacy `forge.yaml` — verify precedence locally). Treat global skill paths (`~/.forge/skills/`, `~/.agents/skills/`, `~/.claude/skills/`, `~/.forge/tailcall-skills/`), `$FORGE_CONFIG`, `.forge.toml`, and `patch-mcp` as version-sensitive and discovery-required; check active CLI output before writing global paths, and record the chosen path in `MIGRATION.md`.

Official sources: [1](https://forgecode.dev/docs/) · [2](https://forgecode.dev/docs/settings/) · [3](https://forgecode.dev/docs/skills/) · [4](https://forgecode.dev/docs/mcp/) · [5](https://github.com/tailcallhq/forgecode)
