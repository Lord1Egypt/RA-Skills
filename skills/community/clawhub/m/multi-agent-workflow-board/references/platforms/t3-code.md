# T3 Code

**Start workers** with `t3_thread_launch`, one thread per task, with `notifyOnCompletion: false`. The user asking for this workflow is the request for new threads. Use `workspaceStrategy` `worktree` for workers that change this project's files. For quick reviews use `delegate_task`, without the board: its result comes straight back to you.

**Names**: T3 Code sets `T3CODE_THREAD_ID`, which the board uses when `--as` is missing. In a T3 thread you may leave out `--as`, both as controller and as worker. Subagents that run inside your own thread inherit your ID, so they must still pass `--as`.

**Get woken**: run `board wait <board>` as a background command, mark it with `t3_background_wait`, and end your turn. T3 Code wakes you when it exits. Background commands may run for 2 hours at most, which is why `wait` stops after 110 minutes; run it again.

**Urgent contact**: for an incident or a deploy clash, a worker may message you directly. It runs `board list <board>` first, and uses `t3_thread_send` to the controller shown on the first line.
