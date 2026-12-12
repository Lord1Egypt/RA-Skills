---
name: oo-wps-mcp
description: "WPS MCP (wps.cn). Use this skill for ANY WPS MCP request — reading, creating, updating, and deleting data. Whenever a task involves WPS MCP, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "WPS MCP"
  author: "OOMOL"
  version: "1.0.7"
  services: ["wps_mcp"]
  icon: "https://static.oomol.com/logo/third-party/wps_mcp.svg"
---

# WPS MCP

Operate **WPS MCP** through your OOMOL-connected account. This skill calls the `wps_mcp` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected WPS MCP. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "wps_mcp" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "wps_mcp" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `call_tool` — Call a current WPS MCP tool with JSON arguments after checking its live schema and behavior annotations. [destructive]
- `clear_range` — Clear cell contents, formatting, or comments in an A1 range of a WPS spreadsheet. [destructive]
- `create_file_with_content` — Create a WPS document, PDF, spreadsheet, or smart sheet and populate it with JSON-friendly content. [write]
- `create_folder` — Create a folder in WPS, defaulting to the personal cloud document root. [write]
- `download_file` — Get download information for a binary WPS file such as DOCX, XLSX, PDF, PPTX, or an image. Online OTL, DBT, and KSHEET documents are unsupported; use read_file for their content.
- `find_range_data` — Find and filter matching rows or cells inside a WPS spreadsheet range.
- `get_file_info` — Get metadata, drive details, extended attributes, or permissions for a WPS file.
- `get_file_link` — Get the online access link for a WPS cloud document.
- `get_range_data` — Read cell values in a zero-based rectangular range from a WPS spreadsheet worksheet.
- `get_sheets_info` — Get worksheet names, IDs, and metadata for a WPS spreadsheet file.
- `get_typed_value` — Read typed cell values (double, date, string, or empty) from an A1 range in a WPS spreadsheet.
- `insert_rows_cols` — Insert rows or columns in a WPS spreadsheet worksheet. [write]
- `list_files` — List entries in a known WPS drive folder with filtering, sorting, and pagination.
- `list_latest_items` — List recently accessed WPS documents with creator and file extension filters.
- `list_my_files` — List entries in the root of the connected user's WPS cloud documents with filtering, sorting, and pagination.
- `list_tools` — Discover the current WPS document, spreadsheet, presentation, PDF, and workspace MCP tools with their live input schemas.
- `range_data_batch_update` — Batch-update spreadsheet cell ranges using snake_case cell_operation_type_* operations. [write]
- `read_file` — Read a WPS cloud document as Markdown, plain text, structured KDC data, or spreadsheet cells according to its format.
- `search_files` — Search WPS cloud documents and folders across drives by file name, content, creator, location, type, or time.
- `update_range_data` — Update spreadsheet cell values, formulas, formatting, merges, or cell pictures in a WPS worksheet. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change WPS MCP state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — WPS MCP is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/wps_mcp
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- WPS MCP homepage: https://www.wps.cn
