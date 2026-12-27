# kiro

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Kiro IDE, CLI, web/mobile and Crew** · Evidence: `version-sensitive` · Runtime: `not-run`.

- **Candidate paths & schemas**: Steering `.kiro/steering/*.md` and `~/.kiro/steering/*.md` (`inclusion: always | fileMatch | auto | manual`, `fileMatchPattern`); `AGENTS.md`; Skills `.kiro/skills/<name>/SKILL.md`, `~/.kiro/skills/<name>/SKILL.md` (precedence over `.agents/skills/` on name collisions); MCP `.kiro/settings/mcp.json` and `~/.kiro/settings/mcp.json` (`mcpServers`); Specs (`.kiro/specs/`), Powers, hooks (`.kiro/hooks/` and CLI V3 `~/.kiro/hooks/`), and CLI custom agents (`.kiro/agents/`). Built-in profile: `kiro` (`kiro-cli`).
- **Version & surface traps**: CLI 3 (V3) uses capability-based `permissions` (`allow`/`ask`/`deny`) and `tools` selectors; CLI 2.x profiles with `allowedTools` or `toolsSettings` without `permissions` are skipped until `/upgrade-agent` converts them. Match installed CLI major version and note CLI custom agents only load declared `skill://` / `file://` resources. Untrusted checkouts cannot supply MCP/hooks on CLI or Skills on Kiro Agent; keep Specs, Powers, Crew scope, and inactive hook drafts separate.
- **Deep dives (progressive load per category)**: [Steering & Skills](kiro/steering-skills.md) · [Agents, Hooks & MCP](kiro/agents-hooks-mcp.md).

Official sources: [1](https://kiro.dev/docs/steering/) · [2](https://kiro.dev/docs/skills/) · [3](https://kiro.dev/docs/custom-agents) · [4](https://kiro.dev/docs/mcp/configuration/) · [5](https://kiro.dev/docs/reference/cli-commands/)
