---
name: piton-scan
description: Run Piton offline static security scan and safe auto-fix after editing AI coding-agent configs (.claude/, .mcp.json, .cursor/, .vscode/tasks.json, AGENTS.md, CLAUDE.md, SKILL.md) or agentic GitHub Actions workflows (.github/workflows/*.yml).
---

# Piton Agent Config & CI Workflow Check

Run this check offline whenever you create or edit agent config files or CI workflows:

```bash
uvx piton-cli scan --repo . --format json
```

## Interpreting Exit Codes
- `0`: Clean (or warnings only). No blocking findings.
- `1`: Blocking `CRITICAL`/`HIGH` findings present.
- `2`: Invalid invocation or malformed input.

## Safe Self-Healing Loop
1. Inspect each finding's `file_path`, `rule_id`, `autofixable`, and `remediation` fields.
2. If any finding has `"autofixable": true`:
   - Preview first: `uvx piton-cli scan --repo . --fix --dry-run`
   - Apply safely (creates backups under `.piton/backups/`): `uvx piton-cli scan --repo . --fix`
3. For findings with `"autofixable": false`, apply the `remediation` guidance manually and re-run:
   ```bash
   uvx piton-cli scan --repo . --format json
   ```
4. Confirm exit code `0` before finishing the task.
