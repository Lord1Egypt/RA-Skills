# Reading test output cheaply

Every line you pull into the conversation is paid for again on each later step, and tool output usually dwarfs the
written messages around it. Read less, and read the right part.

## Before running

- `git diff --stat` and the list of affected paths first. Open full diffs only for the files that matter.
- Run with a flag that prints a summary line if the tool has one, and write full output to a log file.

## While running

- Redirect full output to a file and print the path. Keep the exit status: `cmd > run.log 2>&1; echo $?`.
- When piping through a filter, keep the command's own status (for example `set -o pipefail` or `${PIPESTATUS[0]}`).

## After a failure

1. The exit status and the summary line (counts of passed, failed, skipped).
2. The **first** error, not the last. Later errors are often consequences.
3. Twenty or so lines around that error, from the log file.
4. The log path in your report, so someone else can read the rest.

A bare `tail -n 50` shows the end of the run, which is often a cascade. Search for the first failure marker instead
(`grep -n -m1 -E 'FAIL|error|panic'`) and read around it.

## What to write down

- Revision, command, exit status, counts, the first failure and the log location.
- Skipped or ignored tests that cover the changed path.
- For a flaky test: how often it failed in how many runs, and the conditions.
