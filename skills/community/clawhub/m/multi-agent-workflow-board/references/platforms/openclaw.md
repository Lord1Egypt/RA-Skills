# OpenClaw

Written from the OpenClaw docs. A full run has not been tested.

**Start workers** with `sessions_spawn`. It returns at once, and each result is announced back when the worker ends. Tell workers to end with one line; the details belong on the board. By default a session can have five children at a time, and workers cannot start their own. Workers that change files each need their own worktree: `git worktree add -b <branch> <path> <base>`.

**Sandbox**: workers must see the same board folder as you. If they run in a sandbox, set `BOARD_ROOT` to a folder that all of them can write to, and put it in every brief.

**Get woken**: run this with the `exec` tool, `background: true`, and end your turn:

```sh
board wait <board> --as controller
```

Set the `exec` timeout to 7200 seconds: `wait` runs for up to 110 minutes and the default timeout is 1800 seconds. When the command ends, OpenClaw queues an event and asks for a heartbeat, as long as `tools.exec.notifyOnExit` is on, which is the default. If heartbeats are off, stay in your turn and run `wait` in the foreground with `--max` instead.
