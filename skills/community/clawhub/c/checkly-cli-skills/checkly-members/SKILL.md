---
name: checkly-members
description: List and manage Checkly account members and pending invites with checkly members. Use when auditing account access, filtering members by role/status, updating a member role, or removing a member. Triggers on checkly members, account members, list members, update member role, delete member, pending invites.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly members

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

List account members and pending invites, and safely update or remove existing members.

## Quick start

```bash
# List members and pending invites
checkly members

# Search by name or email and emit JSON for automation
checkly members --search alice --output json

# Filter access by role/status
checkly members --role read_only --status active

# Preview a role change before executing it
checkly members update alice@example.com --email --role read_run --dry-run

# Preview removing a member (see "Deleting members" before executing)
checkly members delete user_123 --id --dry-run
```

## Command reference

```text
checkly members [-s <value>] [--type <value>] [--role <value>] [--status <value>] [-l <value>] [--next-id <value>] [--hide-id] [-o table|json|md]
```

### List flags

| Flag | Description |
|------|-------------|
| `--search`, `-s` | Search members and invites by name or email. |
| `--type` | Filter by item type: `member` or `invite`. |
| `--role` | Filter by role: `owner`, `admin`, `read_write`, `read_run`, `read_only`. |
| `--status` | Filter by status: `active`, `pending`, `expired`. |
| `--limit`, `-l` | Return 1-100 items and enable cursor pagination. |
| `--next-id` | Cursor for the next page; requires `--limit`. |
| `--hide-id` | Hide member and invite IDs in table output. |
| `--output`, `-o` | Output format: `table`, `json`, or `md`. |

## Updating member roles

Use `members update` for role changes. Prefer `--dry-run` first and use `--email` or `--id` to remove ambiguity.

**Warning:** `--force` skips confirmation and changes account access immediately. Run the `--dry-run` form first and get explicit approval for the exact member and role.

```bash
# Preview a role change
checkly members update alice@example.com --email --role read_write --dry-run

# Apply non-interactively after reviewing the preview
checkly members update alice@example.com --email --role read_write --force

# Use an ID when emails are ambiguous or unavailable
checkly members update user_123 --id --role read_only --force --output json
```

```text
checkly members update MEMBER --role <admin|read_write|read_run|read_only> [--email | --id] [--force] [--dry-run] [-o table|json|md]
```

Owners are account-critical; verify current access with `checkly members --role owner` before making ownership/admin changes.

## Deleting members

Deleting members changes account access. Always list and dry-run first; do not use `--force` until the target identity is confirmed.

**Warning:** `--force` skips confirmation and changes account access immediately. Run the `--dry-run` form first and get explicit approval for the exact member and role.

```bash
# Find the member
checkly members --search alice --output table

# Preview deletion
checkly members delete alice@example.com --email --dry-run

# Execute only after explicit confirmation/review
checkly members delete alice@example.com --email --force
```

```text
checkly members delete MEMBER [--email | --id] [--force] [--dry-run]
```

## Automation patterns

```bash
# Export active admins for audit evidence
checkly members --role admin --status active --output json > checkly-admins.json

# Page through members deterministically
checkly members --limit 100 --output json
checkly members --limit 100 --next-id "$NEXT_ID" --output json
```

## Safety checklist

- Treat role updates and deletes as account-access changes.
- Prefer JSON output for scripts and table/Markdown output for human review.
- Use `--dry-run` on `update` and `delete` before applying changes.
- Use `--email` or `--id` explicitly so automation does not rely on CLI inference.
- Do not print or commit API keys; authenticate with `CHECKLY_API_KEY` and `CHECKLY_ACCOUNT_ID` or `checkly login`.
