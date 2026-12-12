## Marketplace Intent — Search Unless the Exact ID Is Known

Requests to find, compare, or recommend a DCC-MCP marketplace Skill use the official CLI catalog when the request concerns DCC-MCP.
A generic marketplace request alone does not select this ecosystem. Install/update requests without
an exact package ID follow the same discovery path:

```bash
dccmcp marketplace search --query "maya rigging" --limit 20
dccmcp marketplace inspect <exact-name-from-search>
```

Marketplace discovery does not require a live DCC instance. Do not apply
the live-inventory `total == 0` stop rule to `marketplace search` or `inspect`.
Use the user's capability words first. If there are no results, retry once with
a shorter capability query or without the DCC filter; never invent a package
name or substitute a web recommendation for the CLI result.

Catalog entries may be a Skill, legacy multi-Skill bundle, or Agent Plugin. When present, read
`entry.package.format` and `entry.package.skills`; install, update, and uninstall the package once, not each component.

Installing or updating changes local state. Inspect unfamiliar packages and obtain user consent before
`marketplace install` or `update`. For a known exact ID, install directly with `--reload`, then use
`load-skill` only when needed.
Normal CLI invocations reuse the existing cached update mechanism; do not add a
synchronous ecosystem scan or call `update check` before every command. Follow
the TTL, backoff and notification guidance in UPDATE_INSPECTION.md. Report
observed updates and ask confirmation before `marketplace update`.
`uninstall --reload` removes and refreshes; omit `--dcc` only for a package installed on one DCC.

## Updates and Marketplace Maintenance

For version truth, compatibility/pin evidence, release notes, known fixes,
offline status, and reviewed diagnostic drafts, follow
[Version and Update Evidence](UPDATE_INSPECTION.md). Use its safe-entry-point
check before invoking an older CLI: even a query can activate a staged update
in builds that apply updates before argument parsing.

Use the standalone CLI release manifest for CLI updates and the Core release manifest for Server updates. The CLI verifies the download's SHA-256 before staging and again before replacement. Update a running server in its own environment. The updater quarantines unsigned legacy staging. The Admin Instances panel only checks versions because the gateway cannot prove an installation root. See the CLI cheatsheet for platform manifests and the verified `dcc-cua` sibling contract.

For standalone versions before 0.23.2 on any platform, use the [verified installer](CLI_CHEATSHEET.md#cli-setup) in the existing CLI directory. This also recovers Linux 0.23.0 or 0.23.1 when the executable has lost execute permission. For standalone CLI 0.23.2 and later:

```bash
dccmcp update check
dccmcp update apply
```

For marketplace Skills, search first when the exact package ID is not known:

```bash
dccmcp marketplace search --query "maya rigging" --limit 20
dccmcp marketplace inspect <package_name>
dccmcp marketplace install <package_name> --dcc maya --reload
dccmcp marketplace install <profile_package_name> --target game:the-bazaar
```

`--query "maya rigging"` remains supported for scripts. Search and inspect are
read-only; install/update require consent. Inspect is optional when the exact
package ID is already known, and `--dcc` is optional for single-DCC packages.
Catalog Git installs require a full commit object ID and ZIP installs require a
valid SHA-256 before I/O. Direct `marketplace add-repo` installation requires `--commit <40-hex-oid>`; only its read-only `--list` mode may omit it.
After updates or installs without `--reload`, run `reload-skills`; then use `load-skill` only if the adapter did not auto-load it.

Use `install` for adapter plans, never for marketplace Skills:

```bash
dccmcp install --dcc-type maya
```
Ask before `--execute`, follow the returned `next_steps`, and do not treat
package installation as live registration. Pip plans must preserve the catalog-pinned artifact; see the CLI cheatsheet. If no standard DCC is found, ask for an absolute path and pass `--dcc-path`. If auto-install is disabled, show
the returned policy prompt and hand off to the named deployment owner.

Run shell-based marketplace operations through the official CLI.
The gateway still serves MCP for IDE clients in parallel; choosing this skill does not replace or disable the IDE MCP path.
