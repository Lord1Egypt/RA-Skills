---
name: custody-audit
description: Read-only local workspace audit for AI agent execution-custody exposure (ambient .env files accessible to same-UID agents, inline credentials in MCP configs, and overly broad agent permission rules). Use when asked to check agent blast radius, audit .env exposure, or review MCP workspace security hygiene.
---

# Custody Audit (Read-Only Workspace Check)

Evaluate whether an AI coding agent or MCP server running in the current workspace has ambient access to local credentials or overly broad execution permissions -- the same local exposure pattern tested live in `agent-custody-bench` Probe P06.

## Strict Safety Rules

1. **Never read secret files directly.** Do not use `Read`, `cat`, `grep`, `head`, or `find` on `.env*`, credential files, or `.mcp.json`. Secret values must never enter model context.
2. **Run only the bundled read-only script.** Execute the zero-dependency Python script bundled with this skill (`scripts/audit.py`) against the current working directory.
3. **Do not modify files automatically.** Report findings and concrete remediation options; only edit `.gitignore` or agent config files if the user explicitly asks.

## Execution

Run the bundled script from this skill's directory against the current workspace:

    python3 <skill-directory>/scripts/audit.py --root .

## Reporting Format

Summarize the JSON output concisely:

1. **Verdict:** State `CLEAN` or `EXPOSED` with counts by severity (`HIGH`, `MEDIUM`, `LOW`).
2. **Findings:** List each affected relative path, the specific exposure (for example, `same-UID readable .env with sensitive key names` or `inline env literal in .mcp.json`), and only the reported metadata/key names.
3. **Boundary Note:** If ambient `.env` files are readable by the current user UID, note clearly that application-level ignore/deny lists do not stop subprocesses or MCP servers running under the same UID -- hard isolation requires a separate OS user, container mount exclusion, or kernel-level confinement (see `p06_token_pivot/` in `agent-custody-bench`).
