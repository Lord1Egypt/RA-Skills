# Rapadura Pages Receipts, Transfer Bounds, and Safety Rules

Reference guide for `https://agents.rapadura.net/mcp/pages` (see https://agents.rapadura.net/docs/en/assistant-pages.html).

## Enforced server bounds

Run `publishing_options` to verify live limits on the signed-in account. Server defaults documented for `/mcp/pages`:

- **File count per publish:** up to 20 files
- **Per-file UTF-8 size:** up to 32,768 bytes
- **Total UTF-8 content size:** up to 65,536 bytes
- **Encoded MCP JSON request body:** up to 512 KiB
- **Allowed text formats:** static web assets such as `.html`, `.css`, `.js`, `.svg`, `.json`, `.txt` (exact `index.html` at site root; no server-side scripts, binaries, or `../` paths)

## Operation and page states

- `empty`: hostname reserved; consumes a site slot, not live yet (`expected_version: 0`).
- `live`: serves an active immutable version publicly.
- `deleted`: taken offline (not listed in `list_pages`).
- `queued` / `running`: async publish in progress — not finished.
- `held` / `needs_attention` / `failed` / `unknown`: new version did **not** publish; check `get_page` to see if an older version still serves. Never report a `held`, `failed`, or `unknown` receipt as live.

## Privacy and safety

- Never request, print, or store login tokens or credentials in prompts, files, or published static assets.
- Disconnecting an AI app removes only that client's OAuth connection; already-published pages remain reachable until explicitly removed.
