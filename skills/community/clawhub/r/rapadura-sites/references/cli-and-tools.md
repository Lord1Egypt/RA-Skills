# Rapadura MCP Tools & CLI Reference

Reference for public member capabilities at `https://agents.rapadura.net/mcp` and the `rapadura` CLI (see https://agents.rapadura.net/docs/agents.md).

## Public member MCP tools (`/mcp` & `rapadura mcp`)

- **Identity & limits:** `whoami`, `show_limits`, `list_zones`
- **Static sites & versions:** `list_sites`, `show_site`, `create_site`, `publish_site` (local `path` via stdio or inline `files` via hosted `/mcp`), `list_versions`, `rollback_site`, `delete_site`, `restore_site`, `site_logs`
- **Custom domains & approvals:** `request_domain`, `list_domains`, `remove_domain`, `list_approvals`
- **Operations & dry runs:** `get_operation`, `list_operations`, `cancel_operation`, `plan_change`

*(Note: Container apps and organizer site tools require explicit staff/organizer permissions; see https://agents.rapadura.net/docs/staff/ only when working for an authorized staff member.)*

## OAuth scopes (`/mcp`)

- `mcp:read`: `site.read`, `env.read`, `caps.read`, `operation.read`
- `mcp:publish`: `site.create`, `site.publish`, `site.rollback`, `site.restore`, `domain.request`, `approval.request`
- `mcp:write`: `env.write`, `cron.write`
- `mcp:admin`: `site.delete`, `artisan.run`
- `mcp`: requests all four member scopes

## Equivalent CLI commands

```sh
rapadura whoami --json
rapadura limits --json
rapadura zones --json
rapadura sites list --json
rapadura publish ./dist --site <slug> --create --json
rapadura rollback <slug> <version> --json
rapadura ops show <op-id> --json
```

## Starter recipes & readiness

- Machine index: https://agents.rapadura.net/docs/recipes/index.json (inspect JSON `maturity` & `qualified` summary rather than HTML gallery alone).
- CLI check: `rapadura recipe readiness <id> --site <host>` (verify account grants and limits before promising a recipe).

## Public profile & Explore (CLI-only, opt-in)

Both `<handle>.rapadura.net` profiles and `https://rapadura.net/explore` discovery are opt-in and currently use the CLI/REST API (no MCP tools yet; agents need explicit `profile.read`/`profile.write` and `listing.read`/`listing.write` grants on named hosts):

```sh
rapadura profile show --json
rapadura profile claim <handle> --revision N --display-name "..." --bio "..." --listing-mode selected
rapadura listing set <host> --revision N --discoverable=true --title "..." --description "..."
```

Guide: https://agents.rapadura.net/docs/en/profiles.md
