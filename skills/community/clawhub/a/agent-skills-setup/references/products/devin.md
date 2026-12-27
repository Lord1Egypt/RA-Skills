# devin

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Devin CLI, Desktop Local and Cloud** · Evidence: `documented-subset` · Runtime: `not-run`.

- **Candidate paths & schemas**: User config `~/.config/devin/config.json` (Windows `%APPDATA%\devin\config.json`), project `.devin/config.json` and gitignored `.devin/config.local.json` (`permissions`, `read_config_from`, `hooks`); MCP in dedicated `~/.config/devin/mcp_config.json`, `.devin/mcp_config.json`, and `.devin/mcp_config.local.json` (`mcpServers` since v3000.3 / Local 3.6, auto-migrated from `config.json`, `${env:VAR}` / `${file:...}` interpolation — compatible with `migrate_context.py patch-mcp`); rules via `~/.config/devin/AGENTS.md` and project `AGENTS.md`, plus skills, hooks, and subagents. Cloud Knowledge, Playbooks, and schedules are UI/API objects.
- **Cautions & check**: Never invoke `/handoff` (network/cloud session transfer) as a local file migration step; exclude auth, sandbox grants, and session state. Verify CLI vs Desktop Local discovery separately.

Official sources: [1](https://docs.devin.ai/cli/extensibility/configuration) · [2](https://docs.devin.ai/cli/reference/configuration/config-file) · [3](https://docs.devin.ai/cli/extensibility/mcp/configuration) · [4](https://docs.devin.ai/desktop/devin-local/customizations) · [5](https://docs.devin.ai/cli/handoff)
