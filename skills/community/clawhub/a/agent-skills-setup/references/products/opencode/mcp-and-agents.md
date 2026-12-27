# OpenCode: `opencode.json` MCP (V1 vs V2) & Agents

Parent: [opencode.md](../opencode.md)

## Config Files & V1 vs V2 MCP Container

- Paths: `./opencode.json`, `./opencode.jsonc`, `./.opencode/opencode.json` (project), and `~/.config/opencode/opencode.json` (global); V2 terminal client uses `~/.config/opencode/cli.json` (auto-migrated from `tui.json(c)`).
- **V1 root key**: `"mcp"` (`mcp.<name>`, `enabled`)
- **V2 root key**: `"mcp.servers"` (`mcp.servers.<name>`, `disabled` instead of `enabled`, `{env:NAME}` interpolation, `protocol`: `auto`/`legacy`/`2026-07-28`, `pool`) — `migrate_context.py` detects and preserves existing `mcp.servers` vs `mcp` cleanly!

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "codegraph": {
      "type": "local",
      "command": ["codegraph", "serve", "--mcp"],
      "environment": { "API_KEY": "${API_KEY}" },
      "cwd": "packages/app",
      "enabled": true
    },
    "remote-docs": {
      "type": "remote",
      "url": "https://mcp.example.com/mcp",
      "headers": { "Authorization": "Bearer ${API_TOKEN}" },
      "enabled": true
    }
  }
}
```

- **OpenCode incompatibilities to guard**:
  - The example’s `packages/app` uses a native OpenCode workspace-relative path on 1.17.4+. Check the source base before translating a relative path, and defer values requiring expansion. [Shared MCP contract](../../mcp.md)
  - OpenCode MCP objects cannot preserve per-tool allow/deny lists (`tool_allow`/`tool_deny`) natively — emit `deferred` instead of dropping restrictions.

## Subagents & Permissions

- Paths: `.opencode/agents/*.md`, `~/.config/opencode/agents/*.md` (and `agents` in V2 / `agent` in V1 entries in `opencode.json`).
- Keep `permissions` / `permission` allow/ask/deny rules separated from portable prompt content unless explicitly audited; V2 plugins live in `.opencode/plugins/` (V1 plugin APIs are incompatible).

Official sources: [mcp servers](https://opencode.ai/docs/mcp-servers/) · [migrate v1](https://opencode.ai/docs/migrate-v1/)
