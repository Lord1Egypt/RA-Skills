# Board reference

`board` means `python3 <absolute path to this skill>/scripts/board.py`. It needs Python 3.9 or later on macOS or Linux, and no packages.

Pass `--as <name>` with every command except `list` and `gate`, which ignore it. The controller uses `controller` (after a takeover, a new name such as `controller-2`). Each worker uses its own unique name, such as `worker-api`. Do not leave it out: a subagent may inherit its parent's environment. Names prevent mistakes; they are not a security control.

## Commands

```sh
# Controller
board init my-goal --as controller
board open my-goal api --title "Fix API retries" --due 4h --as controller
board wait my-goal --as controller
board list my-goal --pending
board ack my-goal api --rev 2 --reply "Use option A: it keeps the old format" --as controller
board ack my-goal api --rev 2 --due 2h --as controller
board close my-goal api --rev 3 --as controller
board open my-goal api --title "Fix API retries" --due 4h --replace --rev 3 --as controller
board takeover my-goal --previous controller --as controller-2

# Worker
board post my-goal api --state working --as worker-api
board post my-goal api --state ready --pr https://github.com/o/r/pull/1 --sha <full 40-character SHA> --as worker-api
board post my-goal api --state ready --evidence /absolute/path/result.md --as worker-api
board post my-goal api --state blocked --need "A or B?" --as worker-api
board wait-reply my-goal api --as worker-api
```

| State | Meaning | Required | Wakes the controller |
| --- | --- | --- | --- |
| `working` | in progress | nothing | no |
| `blocked` | needs a decision | `--need` | yes |
| `ready` | ready to check or merge | `--pr` with `--sha`, or `--evidence` | yes |
| `done` | finished, nothing to merge | same as `ready` | yes |
| `failed` | cannot be done | `--need` | yes |

A task past its due time also wakes the controller.

- **Marks in `list`**: `! ready` and similar need the controller. `handled` means acked, still open. `-` means in progress or not claimed yet.
- **`--rev`** is the revision you read in `list`. If the worker posted since, `ack`, `close` and `--replace` refuse, so nothing is missed. List again.
- **Several reports on one task** all stay until acked. Only a new report on the same pull request replaces the old one.
- **`ack`** marks everything shown for that task as handled and keeps it open. An overdue task also needs a new `--due`.
- **`close`** takes the task off the board. Its name cannot be used again.
- **`--replace`** gives the task to a new worker. An old worker that has posted can no longer write. One that never posted is not blocked, so stop it first.
- **`wait`** ends when something is pending, on an error, or after `--max` (default 110m). It checks every `--every` (default 15m) and costs no tokens while it waits. The newest `wait` replaces older ones.
- **`wait-reply`** ends when the controller has acked or closed the task, or after `--max` (default 9m).
- **`gate`** checks once for schedulers: exit 75 means nothing to do; any other exit means wake the controller.

A report is at most 1 KB, `--need` 300 characters, `--reply` 1,000. Put detail in a file and name it.

Data is plain JSON in `~/.multi-agent-workflow/<board>/board/`. Set `BOARD_ROOT` to move it; every agent on a board must use the same value. Never put secrets on the board.

## Worker brief

Put this in each worker's instructions, filled in:

```text
You own task "<task>" on board "<board>". Your name is "<worker name>". You are a worker, not the controller: do not start other agents.
Board tool: python3 <absolute path>/scripts/board.py
Start:   ... post <board> <task> --state working --as <worker name>
Ready:   ... post <board> <task> --state ready --pr <URL> --sha <full SHA> --as <worker name>
         or --evidence <absolute path> instead of --pr and --sha
Stuck:   ... post <board> <task> --state blocked --need "<question, with options>" --as <worker name>
         (use --state failed if it cannot be done)
After ready, blocked or failed: run ... wait-reply <board> <task> --as <worker name>
         Repeat it while it says there is no reply yet. If the reply asks for more work, post working and continue.
         If the task is closed, stop.
Do not report progress in any other way. For an incident or a risk that cannot be undone, stop what you are doing and post failed at once.
Stay inside your task. Do not merge or deploy unless told so here.
```

## Limits

- Everything runs on one computer. Agents on different machines cannot share a board.
- A report can wait up to one check interval before the controller sees it. Use a shorter `--every` if that matters.
- If `wait` is not running, nobody is told. `list` shows when it last checked.
- Do not update this plugin while a board is open: workers hold the old path.
