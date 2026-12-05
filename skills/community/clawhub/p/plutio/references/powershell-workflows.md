# Plutio PowerShell 7 Workflows

The workflows from [examples.md](examples.md) in PowerShell 7. The same rules apply: credentials
come from the environment, changes run only after the user has agreed, and results are shown in the
conversation, never sent anywhere except the Plutio API.

## Setup

In OpenClaw, set `PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY` and `PLUTIO_SECRET` in the skill's settings.
In a terminal, read the secrets without echo:

```powershell
$env:PLUTIO_SUBDOMAIN = "your-subdomain"
$env:PLUTIO_APP_KEY = Read-Host -MaskInput 'Plutio app key'
$env:PLUTIO_SECRET = Read-Host -MaskInput 'Plutio secret'
$cli = "$env:USERPROFILE\.openclaw\workspace\skills\plutio\scripts\plutio-cli.py"
python3 $cli list-projects
```

Without the variables, the CLI asks with a hidden prompt, or reads two lines (app key, then secret)
from stdin with `--credentials-stdin`.

Each `list-*` call returns one page (50 items by default, `--limit` up to 1000). The workflows
below use `--limit 1000`; for larger projects, repeat with `--skip 1000`, ... until a page comes
back shorter, or say that the result covers only the first page.

## Workflow 1: Today's open tasks in a project

```powershell
$today = Get-Date -Format "yyyy-MM-dd"
$tasks = python3 $cli list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json | ConvertFrom-Json
$tasks | Where-Object { "$($_.dueDate)".StartsWith($today) } | Select-Object -ExpandProperty title
```

## Workflow 2: Create a task the user described

Show the title, board, column and due date first; create it once the user agrees:

```powershell
python3 $cli create-task --title "Prepare notes for the client meeting" `
  --board-id "BOARD_ID" --group-id "GROUP_ID" --due-date "2026-03-15" --dry-run
```

## Workflow 3: Close several tasks, with one confirmation

```powershell
$open = python3 $cli list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json | ConvertFrom-Json
$open | Where-Object priority -eq "high" | Select-Object _id, title    # show this list to the user

# preview every change and show all of them to the user together
foreach ($id in @("ID_1", "ID_2")) {
  python3 $cli update-task --task-id $id --status closed --dry-run
}
# after the user has approved exactly this list, run each with its own code:
python3 $cli update-task --task-id ID_1 --status closed --confirm CODE_1
```

## Workflow 4: Assign a task to a person

`list-people` returns names, emails and IDs; use it to find the ID and don't repeat emails unless
asked.

```powershell
$people = python3 $cli list-people --json | ConvertFrom-Json
$person = $people | Where-Object { $_.name.first -eq "John" } | Select-Object -First 1
if ($person) { python3 $cli update-task --task-id "TASK_ID" --assignee-id $person._id --dry-run }
```

## Workflow 5: High-priority summary for the user

```powershell
$tasks = python3 $cli list-tasks --project-id "PROJECT_ID" --limit 1000 --status open --json | ConvertFrom-Json
$tasks | Where-Object priority -eq "high" | ForEach-Object { "- $($_.title)" }
```

## Workflow 6: Update custom fields

```powershell
python3 $cli update-task --task-id "TASK_ID" --custom-fields '{"status_custom":"in_progress"}' --dry-run
```

## Checking for errors

`python3` sets `$LASTEXITCODE`: 0 on success, 1 for an API error, 2 for missing credentials or an
invalid argument. Messages never contain the credentials. Local argument errors never repeat the
values you passed; errors from the Plutio API are shown as Plutio returns them and may quote them.

```powershell
python3 $cli list-projects
if ($LASTEXITCODE -ne 0) { Write-Warning "plutio-cli failed with exit code $LASTEXITCODE" }
```
