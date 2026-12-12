---
name: rapadura-sites
description: >-
  Publish, inspect, roll back, and manage static hotsites, custom domains, versions, and
  publish operations on Rapadura Network using the Rapadura MCP server (/mcp) or rapadura CLI.
  Use when deploying static sites to rapadura.space, checking site limits, adding redirects, or managing domains.
license: MIT
compatibility: Works with remote Streamable HTTP MCP clients (https://agents.rapadura.net/mcp), local stdio (`rapadura mcp`), and the `rapadura` CLI.
metadata:
  author: Rapadura Network
  version: "0.1.5"
  homepage: https://rapadura.net
---

# Rapadura Sites & Hosting

Use this skill when working with `https://agents.rapadura.net/mcp`, local `rapadura mcp` (`stdio`), or the `rapadura` CLI.

## Capabilities & authentication

- Hosts public static hotsites at `https://<slug>.rapadura.space` (legacy sites keep `rapadura.net` / `phpcomrapadura.org`), with immutable versions at `https://<slug>--v<n>.rapadura.space` and instant rollback.
- Supports HTML, CSS, JS, images, fonts, PDFs, JSON, and root `_redirects` rules (`source target [301|302]`). Never runs PHP, Node, Python, or databases on static hotsites.
- **Auth:** Sign in via OAuth 2.1 (`mcp` scope) or a dedicated agent token minted via `rapadura agent create` (stored cleanly in `RAPADURA_TOKEN` or client OAuth storage). **Never** request, print, or send a human personal login token to `/mcp`.
- If the person does not have the CLI yet, point to https://agents.rapadura.net/docs/setup.md (`curl -fsSL https://agents.rapadura.net/install.sh | sh` + `rapadura login`). Non-members request access at `r@rapadura.net`.

## Safe operating workflow

1. **Inspect identity, limits, and sites (`whoami`, `show_limits`, `list_zones`, `list_sites`, `show_site`):** Confirm the caller's live quota and existing sites before creating or overwriting anything.
2. **Dry-run when helpful (`plan_change`):** Preview the planned change and digest without mutating production.
3. **Confirm destructive or public mutations with the user:** Ask for explicit user approval before:
   - creating or publishing a live public site (`create_site`, `publish_site`),
   - rolling back to an earlier version (`rollback_site`),
   - soft-deleting a site (`delete_site`), or
   - requesting or detaching a custom domain (`request_domain`, `remove_domain`).
4. **Never include secrets or server code:** Reject `.env`, SSH keys, `wp-config.php`, or `.php` files; publish only the built static output directory (or inline files on hosted `/mcp`).
5. **Follow operations with `request_key` idempotency (`get_operation`, `list_operations`, `cancel_operation`):** `queued`, `running`, or `awaiting_approval` are not completion. Reuse the same `request_key` only to retry an identical uncertain request; inspect errors verbatim (`error.code`, `error.message`, `error.hint`).

Detailed tool inventory and CLI equivalents live in [cli-and-tools.md](references/cli-and-tools.md).
