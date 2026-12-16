# Why each rule exists

Read when a rule in SKILL.md seems too strict. Each comes from a brief that missed it; the examples are from different
kinds of project.

- **Own copy per editing helper.** A branch forked from an old base nearly deleted a guard added since. Rebasing and
  diffing against the base before reporting catches it.
- **No checkout in a shared copy.** A read-only reviewer left the shared checkout on a detached head, and the next
  merge failed.
- **Stop only your own processes, by ID.** A pattern-matched kill (`pkill -f "test-runner ..."`) ended two other
  helpers' runs.
- **One focused run per slice.** On a shared runner, one focused run spent minutes queued and compiling for seconds of
  testing; many small runs multiplied the wait.
- **Split by evidence.** Two features shared one module and one test harness, so one helper took both. Two others
  shared neither, so they went separately.
- **Name which check covered which real path.** A test's headline and a commit id hid a gap: the bug lived behind a
  helper test where the real path could not run.
- **Report in about ten lines.** The requester rereads the report at every later step, so each extra line is paid
  again.
- **Concrete boundary cases.** "Test edge cases" produced nothing; "a project replaced mid-drag" produced a bug.
- **No heavy or windowed runs on your own machine** unless it needs that screen: one run froze a laptop mid-session.
