---
name: rapadura-pages
description: >-
  Publish, inspect, and track public static pages on Rapadura Network through the hosted
  Pages MCP server (/mcp/pages). Use when asked to reserve a page hostname, publish HTML/CSS/JS
  or text assets as an immutable version, check publish operation receipts, or inspect page quota.
license: MIT
compatibility: Works with remote Streamable HTTP MCP clients connected to https://agents.rapadura.net/mcp/pages via OAuth 2.1 (scope pages).
metadata:
  author: Rapadura Network
  version: "0.1.5"
  homepage: https://rapadura.net
---

# Rapadura Pages

Use this skill when interacting with the Rapadura Pages MCP server (`https://agents.rapadura.net/mcp/pages`).

## Access & scope

- Requires an approved Rapadura Network account with active membership in the `PHPcomRapadura` GitHub organization.
- Non-members or pending accounts can request access by emailing `r@rapadura.net`.
- OAuth grants only the `pages` scope: it cannot access unrelated account settings, agent tokens, or container apps.

## Workflow & tools

1. **Check options & quota first (`publishing_options`):** Check available zones (`rapadura.space`, legacy zones), limits, and used site slots. Note that empty hostname reservations consume site slots even when zero versions are published.
2. **List or inspect owned pages (`list_pages`, `get_page`):** `list_pages` shows published pages (excluding empty reservations and deleted pages). Read `get_page` before replacing an existing page so you pass the exact `expected_version`.
3. **Reserve only when creating a new page (`reserve_page`):** Confirm with the user before reserving a hostname because reservations immediately consume one site quota slot.
4. **Publish the complete text file set (`publish_page`):**
   - Ask for explicit user confirmation before publishing or replacing a live public page.
   - Published static pages are **publicly reachable** by anyone with the URL.
   - Send the **full file set** on every update (omitted files are removed; include `index.html` at the root).
   - Pass inline UTF-8 text files only (no base64/binary files, no `.php`/server scripts, no `..` traversal paths, no `.env`/credentials).
   - Provide `expected_version` (`0` for an empty reservation; current live version for replacements) and a fresh ASCII `request_key`. Repeat the exact same `request_key` with identical arguments only to recover an uncertain network failure.
5. **Follow operations to completion (`get_publish_status`, `list_publish_operations`):**
   - `queued`, `running`, `awaiting_approval`, or `needs_attention` mean the version is not live yet.
   - Only `succeeded` without a `held` reason (and confirmed via `get_page`) proves the new version is serving live.
   - Read receipts and limits in [receipts-and-limits.md](references/receipts-and-limits.md).
