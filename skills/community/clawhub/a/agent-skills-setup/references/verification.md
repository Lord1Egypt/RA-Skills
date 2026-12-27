# Verify content and behavior separately

Use existing host tools. Do not install verification services or run imported
commands. Check a representative case first; see [CLI workflow](cli-workflow.md).

## Before writing

Confirm destinations, scope, imports and current contents; re-read if concurrent
edits appear. Refuse traversal, out-of-root links and mixed host paths. Back up
only affected files, privately and outside auto-load trees. Never include
credential-bearing backups in transfer output. A preview writes no files or
reports unless requested. Preserve unrelated Git changes and config.

| Evidence | Requires | Does not prove |
| --- | --- | --- |
| Structure/example | Package checks or deterministic fixtures | Agent/IDE behavior |
| Syntax | Actual parser and redacted result | Discovery, activation or connection |
| Content | Body, imports, scope and matching/nonmatching cases | Native loading |
| Native discovery | Observed loader/UI, version, host and OS | Invocation or connection |
| Activation | Positive and negative native invocation | Broad compatibility |
| Runtime/connection | Separately authorized execution and observed outcome | Safety for every server |

Mark `pass`, `fail`, `not-run` or `blocked` with reasons. Unavailable clients do
not imply syntax failure; syntax success is not discovery. Even status/list
commands can start servers: check side effects and authorization first.

## Non-interactive native discovery commands

When native CLI binaries are available in an isolated test host or VM, use these
verified non-interactive commands (always pass `</dev/null` and a timeout, and
never probe against real credentials or untrusted production workspaces):

| Client | Native Discovery Commands | Trust / Isolation Notes |
| --- | --- | --- |
| `claude-code` | `claude mcp list`, `claude agents --json` | Project `.mcp.json` shows pending approval until trusted in an interactive session. |
| `codex` | `codex mcp list`, `codex mcp get <name>` | `CODEX_HOME` must point to an existing writable dir **outside `/tmp`**; project `.codex/config.toml` requires `[projects."<ws>"] trust_level = "trusted"` in user `config.toml`. |
| `gemini-cli` | `gemini mcp list`, `gemini skills list` | Project skills/MCP are suppressed until workspace is listed as `TRUST_FOLDER` in `~/.gemini/trustedFolders.json`. |
| `opencode` | `opencode debug config`, `opencode debug skill`, `opencode mcp list` | `debug config` / `debug skill` inspect config without spawning MCP servers; uses `{env:VAR}` interpolation (not `${VAR}`). |
| `qwen-code` | `qwen mcp list` | Non-interactive `qwen skills list` requires an auth type configured. |
| `copilot-cli` | `copilot mcp list`, `copilot skill list`, `copilot instruction list` | Workspace `.mcp.json` requires folder trust in `~/.copilot/config.json` (`trustedFolders`). |
| `cline` | `cline config rules`, `cline config skills`, `cline config mcp` | Use `cline config <kind>` (not `cline mcp list`); pass `CLINE_TRUST_WORKSPACE=1` for headless folder trust. |
| `kilocode` | `kilocode debug config`, `kilocode debug skill`, `kilocode mcp list` | Loads `.kilo/` and `kilo.json` (plus legacy `opencode.json` / `.kilocode/`). |
| `amp` | `amp mcp list` (or `amp --settings-file <path> mcp list`) | Reads flat dotted key `"amp.mcpServers"` in `~/.config/amp/settings.json`. |
| `mistral-vibe` | `vibe config schema` | Validate `.vibe/config.toml` / `~/.vibe/config.toml` `[[mcp_servers]]` array-of-tables entries against the emitted JSON Schema. |

Check fixture-level no-op proofs, no preview or outside-root writes, rejection of
tracked secret writes, private backups, and permissions (0700 directory, 0600
secret files). On Windows, check the native ACL. Private writes accept only the
current user, the owner, SYSTEM and local administrators. A shared target returns
`unsafe_windows_acl`; choose a private destination and repeat the operation.
Output names/fingerprints only, never raw values.

## Delivery and recovery

Account for all selected logical objects, including prompts/agents/memory.
Mark each copied, converted, unchanged, conflict, draft, deferred, excluded or
failed. Reconcile counts without double-counting aliases or hiding siblings.
Report source/target, scope, semantic loss, dependencies, unchanged neighbors,
repeat-run result, residual risks and approvals. A mixed result is partial.
Report syntax, native discovery, activation and runtime separately, never call
not-run fully verified. Do not imply an implicit install, connection or hook run.

Use the [report template](../assets/migration-report.md) when requested or when work
must travel. Use logical roots in a portable/public report, never private paths,
usernames, identities or raw logs. Review redaction manually. Keep executable
drafts and backups outside auto-load paths; omit credentials, trust and history.

Recover only this task's edits from reviewed backups, only if current contents
still match the last write. Preserve concurrent edits and report conflicts.
Never claim universal atomic rollback, restore an entire tree, or hard-reset
Git. Re-read and recompute before another attempt.
