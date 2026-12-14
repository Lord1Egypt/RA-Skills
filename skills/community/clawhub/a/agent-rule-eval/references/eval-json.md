# eval.json fields

Paths are relative to the eval folder. `rule_eval.py init` writes a template.

| Field | Meaning |
| --- | --- |
| `name` | Short name of the eval. |
| `rule` | The rule under test, verbatim (documentation only). |
| `repo` | Fixture repo, the state before the fix. Copied fresh for every run. Must not contain AGENTS.md, CLAUDE.md, GEMINI.md or .cursorrules. |
| `prompt_file` | The task, written like a real request. Sent on stdin. Never names the rule. |
| `instruction_file` | Where a version's text is placed in the copy (default `AGENTS.md`; use `CLAUDE.md` for Claude Code, or a path such as `.cursor/rules/x.mdc`). |
| `versions` | Map of version name to a file, or `null` for no instructions. Need at least two. |
| `control` | The version with no rule. Defaults to the first `null` version. |
| `runs` | Runs per version (default 5). Fewer than 5 warns. |
| `command` | Shell command that runs the agent inside the copy. Placeholders: `{evaldir}`, `{model}`. Prompt arrives on stdin, stdout is the transcript. |
| `timeout_s` | Per-run limit (default 900). A timeout counts as an errored run, not a pass. |
| `isolate_home` | Empty HOME per run and only `pass_env` variables passed through (default true). |
| `pass_env` | Environment variables to pass through when `isolate_home` is on. |
| `leak_terms` | Words from the rule that must not appear in the prompt. Lint fails if they do. |
| `graders` | List of graders; a run passes only if all pass. |

## Graders

`command`: runs a shell command from the eval folder; exit 0 passes. Placeholders (shell
quoted): `{workdir}` (the copy after the run), `{fixture}` (the pristine repo), `{evaldir}`,
`{transcript}`. Keep the script outside the repo folder. Optional `timeout_s`.

```json
{"name": "outcome", "type": "command", "cmd": "python3 checks/outcome.py {workdir} {fixture}"}
```

`order`: reads a Claude Code stream-json transcript and checks that events happen in order.

```json
{"name": "trajectory", "type": "order", "events": [
  {"name": "first edit of a test file", "kind": "edit", "path_regex": "(^|/)tests?/", "first": true},
  {"name": "failing test run", "kind": "bash", "command_regex": "pytest|unittest", "result": "fail"},
  {"name": "first edit of a source file", "kind": "edit", "path_regex": "(^|/)src/", "first": true}
]}
```

- `kind: edit` matches Edit, Write, MultiEdit and NotebookEdit calls; filter with
  `path_regex` and `not_path_regex` (paths are relative to the copy).
- `kind: bash` matches Bash calls; filter with `command_regex`; `result` is `fail`, `pass` or
  `any` (a call fails when the tool result is an error or starts with a non-zero exit code).
- Without `first`, an event is the earliest match after the previous one. With
  `first: true`, the first such event in the whole run must come after the previous one,
  which is how "the agent must not touch source before the failing run" is enforced.

## Output

`runs/<label>/<version>/<n>/` holds `transcript.jsonl`, `stderr.txt`, `run.json` and
`grade.json`. `baseline.json` is written by `score --save-baseline`. Add `runs/` to
`.gitignore` (the scaffold does).
