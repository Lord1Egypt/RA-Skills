# mmx-cli

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**MiniMax multimedia/service CLI** · Evidence: `provider-or-installer` · Runtime: `not-run`.

`MiniMax-AI/cli` (`mmx`) is a Node.js (18+) media/service CLI and Skill package distributed via npm or the `skills` CLI (requires explicit user confirmation before installing; repo `skill/` with `SKILL.md` and `h3-video` references), not a coding-agent host with native rules/MCP. It stores auth/config under `~/.mmx/config.json` (`MMX_CONFIG_DIR`) and provides `mmx agent setup` for external harnesses, while MiniMax's MCP server lives separately in `MiniMax-AI/MiniMax-MCP`. Route installed Skills to the consuming agent's profile and exclude `mmx` API host/key config unless specifically migrating `.env` service vars.

Official sources: [1](https://github.com/MiniMax-AI/cli)
