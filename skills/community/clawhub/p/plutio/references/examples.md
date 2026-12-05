# Plutio Integration Examples

Common workflows with the Plutio skill, in bash. For **PowerShell 7**, see
[powershell-workflows.md](powershell-workflows.md).

Every example assumes the credentials and subdomain come from the environment (see Setup) and
uses `CLI` for the script path:

```bash
CLI=~/.openclaw/workspace/skills/plutio/scripts/plutio-cli.py
```

Commands that change the workspace (`create-task`, `update-task`) are run first with `--dry-run`,
which prints the exact change and a confirmation code without sending anything; after the user
agrees, the same command runs with `--confirm CODE`. A changed command no longer matches the code. Results are shown to the user in the conversation; none of these
workflows sends data anywhere except to the Plutio API.

## Setup

In OpenClaw, set `PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY` and `PLUTIO_SECRET` in the skill's settings.
In a terminal, read the secrets without echo so nothing lands in your shell history:

```bash
export PLUTIO_SUBDOMAIN="your-subdomain"
read -rsp "Plutio app key: " PLUTIO_APP_KEY && echo && export PLUTIO_APP_KEY
read -rsp "Plutio secret: " PLUTIO_SECRET && echo && export PLUTIO_SECRET
python3 "$CLI" list-projects
```

Without the variables, the CLI asks with a hidden prompt, or reads them from stdin with
`--credentials-stdin` (two lines: app key, then secret). The CLI caches the short-lived OAuth token
in `~/.config/plutio/token.json`.

Each `list-*` call returns one page (50 items by default, `--limit` up to 1000). The workflows
below use `--limit 1000`; for larger projects, repeat with `--skip 1000`, `--skip 2000`, ... until a
page comes back shorter, or tell the user the result covers only the first page.

## Workflow 1: Today's open tasks in a project

```bash
TODAY=$(date +%Y-%m-%d)
python3 "$CLI" list-projects            # find the project ID
python3 "$CLI" list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json \
  | jq -r --arg d "$TODAY" '.[] | select((.dueDate // "") | startswith($d)) | .title'
```

## Workflow 2: Create a task the user described

For example, when the user asks to turn a meeting in their calendar into a task. Show the title,
board, column and due date first, then create it once they agree:

```bash
python3 "$CLI" create-task \
  --title "Prepare notes for the client meeting" \
  --board-id "BOARD_ID" --group-id "GROUP_ID" \
  --due-date "2026-03-15" --dry-run
```

Plutio's create endpoint reliably stores title, board and group. If the due date or priority did
not stick, set them with `update-task --task-id ... --due-date ...`.

## Workflow 3: Close several tasks, with one confirmation

List first, show the list to the user, and close only after they confirm that exact list:

```bash
python3 "$CLI" list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json \
  | jq -r '.[] | select(.priority=="high") | "\(._id)\t\(.title)"'

# preview every change; show all of them to the user together
for TASK_ID in ID_1 ID_2 ID_3; do
  python3 "$CLI" update-task --task-id "$TASK_ID" --status closed --dry-run
done
# after the user has approved exactly this list, run each with its own code:
python3 "$CLI" update-task --task-id ID_1 --status closed --confirm CODE_1
```

## Workflow 4: Assign a task to a person

`list-people` returns members' names, emails and IDs. Use it to find the ID; don't repeat
email addresses back unless the user asks.

```bash
PERSON_ID=$(python3 "$CLI" list-people --json \
  | jq -r '.[] | select(.name.first=="John") | ._id' | head -1)
python3 "$CLI" update-task --task-id "TASK_ID" --assignee-id "$PERSON_ID" --dry-run
```

## Workflow 5: High-priority summary for the user

Collect the high-priority open tasks and show them in the conversation:

```bash
python3 "$CLI" list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json \
  | jq -r '.[] | select(.priority=="high") | "- \(.title)"'
```

To have this delivered somewhere else (a chat channel, an email), the user sets that up with their
own tools; this skill only reads from and writes to Plutio.

## Workflow 6: Update custom fields

```bash
python3 "$CLI" update-task --task-id "TASK_ID" \
  --custom-fields '{"status_custom":"in_progress","reviewed":true}' --dry-run
```

`--custom-fields` must be a JSON object.

## Workflow 7: Filter tasks locally

```bash
python3 "$CLI" list-tasks --project-id "PROJECT_ID" --limit 1000 --json \
  | jq '.[] | select(.priority == "urgent" or .priority == "high") | {title, status, dueDate}'
```

## Error handling

| Message | Meaning |
|---|---|
| `No Plutio credentials available` (exit 2) | Set the variables, or run in a terminal for the hidden prompt |
| `Invalid arguments (--x)` (exit 2) | That command doesn't take `--x`; see the command table in SKILL.md |
| `API Error: 401` | Wrong or deleted API application credentials |
| `API Error: 403` | The API application may not change that field; use the Plutio UI |
| `API Error: 429` | Rate limit (about 1000 calls per hour); wait and retry |

Add `--json` to see the raw API response of a successful call.
