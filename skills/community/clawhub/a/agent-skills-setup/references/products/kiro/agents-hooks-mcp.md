# Kiro: Custom Agents, Hooks & MCP

Parent: [kiro.md](../kiro.md)

## Custom Agents (`.kiro/agents/`, `~/.kiro/agents/`)

- Defined as `.json` (legacy/v2) or `.md` with YAML frontmatter (`tools`, `model`, `permissions`, `mcpServers`, `resources` using `file://...` or `skill://...`).
- **CLI v2 vs v3 trap**: CLI V3 uses capability-based `permissions` (`allow`, `ask`, `deny`) and `tools` selectors; CLI 2.x JSON profiles containing `allowedTools` or `toolsSettings` without a `permissions` block are skipped by V3 until `/upgrade-agent` converts them. Confirm installed CLI major version and note that custom agents only load declared `skill://` / `file://` resources unless specified.

## Hooks (`.kiro/hooks/`, `~/.kiro/hooks/`) & MCP (`.kiro/settings/mcp.json`)

- **Hooks**: `v1` JSON files under `.kiro/hooks/*.json` (and `~/.kiro/hooks/` in CLI V3) supporting `PreToolUse`, `PostToolUse`, and file-save triggers with optional `matcher` filters and `command` (STDIN JSON) or `agent` actions; hooks with `enabled: true` activate automatically on matching triggers (verify unconfirmed CLI flag availability against `kiro-cli --help`). Untrusted project checkouts cannot supply MCP servers or hooks on CLI.
- **MCP**: Project `.kiro/settings/mcp.json`, User `~/.kiro/settings/mcp.json` (root key **`mcpServers`**; `disabled: true` suppresses a server; `kiro-cli mcp add` / `list` and `/mcp` manage servers, while `mcp import` is not corroborated in the CLI reference). In CLI v3 custom agents, MCP entries can also be embedded per agent and override workspace/global configs.

Official sources: [custom agents](https://kiro.dev/docs/custom-agents) · [mcp configuration](https://kiro.dev/docs/mcp/configuration/) · [hooks](https://kiro.dev/docs/hooks/) · [cli commands](https://kiro.dev/docs/reference/cli-commands/)
