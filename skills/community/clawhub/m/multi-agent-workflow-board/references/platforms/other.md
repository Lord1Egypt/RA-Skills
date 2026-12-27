# Other platforms

Not tested. The board only needs an agent that can run shell commands on the same computer.

**Start workers** with the platform's own subagents or background sessions. If it has none, write each brief to a file and ask the user to open one session per file.

**Get woken**: if the platform wakes you when a background command ends, run `board wait <board> --as controller` that way and end your turn. If it does not, or you are unsure, stay in your turn and run it in the foreground with a `--max` below the platform's command time limit, repeating while tasks are open. Otherwise ask the user to say "check the board" now and then.
