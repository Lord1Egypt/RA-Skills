---
name: run-tests
description: Chooses and runs the project's checks for a change, reads the output cheaply and reports what a pass proves. Use when asked to run tests, check behaviour, verify a fix, reproduce a flaky test or report test results.
---

# Run tests

A test result is evidence about one revision and one set of inputs. Run the right checks, read them whole, and report
only what they prove.

## The work

- **Find the project's required checks and exact commands:** its instructions (Project facts, if it has them), README,
  CI configuration, Makefile or package scripts. If none is written down, use the language's usual runner (`go test
  ./...`, `pytest`, `npm test`, `cargo test`, or a notebook run top to bottom in a fresh kernel), say that you chose
  it, and offer to record it.
- **Run the checks for the changed behaviour first,** then the whole suite, with the real entry point's smoke check
  (start the program, call the endpoint, run the script).
- **A new regression check** must catch the symptom on the code from before the fix, or on the defect reproduced in
  the fixture: keep that red-then-green result.
- **At a boundary with something outside your code** (the operating system, a database, another service), verify an
  outcome from outside the program: the file the save dialog wrote, the row stored, the message delivered, the window
  in front.
- **Parallel tests** get separate data, ports and display state; if shared hardware would distort timings, queue.
- **Heavy runs** (full suites, builds, GUI checks) go to the machine or queue the project designates. With none, run
  them where you are, at low priority, and say so. Use another machine only if you were given it.
- **Run the proving command on the exact revision,** and read the complete output and the exit status.

## Traps

- Keep the first failed log. Before retrying, record what failed and why, or say the cause is unknown. An unexplained
  failure stays open after a passing retry.
- Reproduce the original conditions: load, order, timing. For races, wait on an observable event or use a fake clock
  instead of sleeping.
- Extend an existing check that covers the path; add a new case when the old ones could still pass with the
  regression present.

## Done when

The report gives the revision, the paths affected, the command, the number of checks and any ignored case that
matters, plus a hash for a binary or package. For a failing run it gives the exit status, the first error and the log
path.

## Read more

- [references/reading-output.md](references/reading-output.md): when a run fails or its output is long (output costs
  again on every later call; a bare `tail` can miss the cause).
- [speed-up-tests](../speed-up-tests/SKILL.md): when the suite is slow. [fix-bugs](../fix-bugs/SKILL.md): when you
  need the cause of a failure.
