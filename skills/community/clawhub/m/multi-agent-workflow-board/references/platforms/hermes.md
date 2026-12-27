# Hermes Agent

Written from the Hermes docs and source. A full run has not been tested.

**Start workers** with `delegate_task`. They run in the background and post their result back when they end. Tell them to end with one line; the details belong on the board. Workers stop if this session closes or Hermes restarts; the board keeps the tasks, but you must start new workers. Workers that change files each need their own worktree: `git worktree add -b <branch> <path> <base>`.

**Other terminal backends**: if commands run in a container or on another machine, all workers must use the same one, with a shared `BOARD_ROOT`.

**Get woken**: run this with the `terminal` tool, `background=true` and `notify_on_complete=true`, and end your turn:

```sh
board wait <board> --as controller
```

If you get no notification, stay in your turn and run `wait` in the foreground with `--max` below the tool's time limit.
