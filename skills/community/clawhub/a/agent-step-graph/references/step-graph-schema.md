# Step graph schema

A step graph is one JSON file. Run `python3 scripts/stepgraph.py validate <file>` after every edit.

```json
{
  "name": "python-fix: syntax, tests, report",
  "steps": [
    { "id": "syntax", "run": ["python3", "-c", "..."], "guards": [ { "type": "exit_code", "equals": 0 } ] },
    { "id": "tests", "run": "cd project && python3 -m unittest discover -s . 2>&1",
      "guards": [ { "type": "exit_code", "equals": 0 }, { "type": "stdout_regex", "pattern": "^OK$" } ],
      "volatile": true },
    { "id": "ship-call", "type": "decision", "ask": "Merge now, or wait for the reviewer?" }
  ]
}
```

## Top level

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | no | Label printed in the report |
| `steps` | yes | Non-empty list, in run order |

## Step fields

| Field | Applies to | Meaning |
| --- | --- | --- |
| `id` | all | Lowercase letters, digits, `-`, `_`. Unique. |
| `type` | all | `run` (default) or `decision` |
| `run` | run | A list of strings (no shell) or one string (shell). Literal arguments only. |
| `guards` | run | One or more checks. Required. All must pass. |
| `needs` | all | Ids that must pass first. Default: the previous step. `[]` makes a root. Must be listed earlier. |
| `timeout` | run | Seconds before the step is killed and handed off. Default 600 (`--timeout`). |
| `volatile` | run | Re-run on every `--resume` even if it passed (use for tests). |
| `confirmed` | run | Who said yes to a risky command, in the user's words. Required for `git push`, `sudo`, `rm -rf`, publish, deploy, `DROP TABLE`, and similar. |
| `ask` | decision | The question for the model or person. Required. |
| `note` | all | Free text for humans. |

A decision step has no `run` or `guards`. The runner always stops at it until you pass
`--decide <id>` on a later run. Answering it later is recorded against the steps before it, so
if an earlier step changes, the answer must be given again.

## Guards

Paths are relative to the working folder (the graph's folder, or `--cwd`); absolute paths and `..` are rejected.

| Type | Fields | Passes when |
| --- | --- | --- |
| `exit_code` | `equals` (int) | the exit code is exactly that |
| `file_exists` | `path` | the path exists |
| `file_missing` | `path` | the path does not exist |
| `file_nonempty` | `path` | the file exists and is not empty |
| `file_contains` | `path`, `text` | the file holds the text |
| `file_regex` | `path`, `pattern` | a line-anchored regex matches the file |
| `stdout_contains` | `text` | standard output holds the text |
| `stdout_regex` | `pattern` | a line-anchored regex matches standard output |
| `stderr_empty` | none | standard error is empty |

Guards read the receipt the step really produced. Some tools print to standard error (Python's
`unittest`); add `2>&1` to a string command to check its output.

## Writing good guards

- Pair `exit_code` with something only success produces: the output file, a summary line such as `^OK$`, a count.
- Check the thing the next step needs. If the next step reads `dist/app.js`, guard on that file.
- Keep each guard cheap and exact. A guard that needs judgment ("the output looks right") means the step is a decision.
- A passing guard proves only its own condition. It does not prove the task is right.

## Commands

- `python3 scripts/stepgraph.py validate <graph> [--previous old.json] [--allow-weaker]`: exit 0 valid, 1 invalid.
- `python3 scripts/stepgraph.py run <graph> [--cwd DIR] [--resume] [--decide ID] [--dry-run] [--timeout S] [--json]`: exit 0 DONE, 2 HANDOFF, 1 invalid or error. Validation always runs first; an invalid graph is never executed.
- `python3 scripts/stepgraph.py stats <graph>`: runs, steps with no model turn, steps that hand off most.

State and the ledger live in `.stepgraph/` beside the graph (git-ignored): `state.json` records which steps passed (with a hash of the step and everything upstream), `ledger.jsonl` gets one line per run.
