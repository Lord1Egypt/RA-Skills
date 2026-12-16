# Examples of bugs with a misleading first explanation

Each is an example from a different kind of project. Take the lesson, not the details.

- **A timing test that measured the wrong event** (rate limiter). The test read a worker's call and then relied on
  wall-clock time. On a busy machine neither marked when the pacing guarantee began. Observe the event the rule
  promises, or use a fake clock.
- **A fix that held in one place only** (web page, then web API). A copy button was moved off a long line, but phone
  browsers still broke the line after hyphens. In another project a date-parsing fix reached one endpoint while two
  others used their own copy of the parser. After fixing a rule, check the same rule at other sizes and platforms,
  and in every sibling that uses it.
- **A file mode set by the wrong process** (publishing script). A private file came out world-readable because its
  mode came from the publisher's default permission mask. Fix where the mode is produced, not where it is noticed.
- **Paths resolved from the wrong directory** (build script). Run from a secondary checkout made with `git worktree`,
  it wrote its output beside the checkouts. Resolve shared locations from the repository's root or common git
  directory (`git rev-parse --show-toplevel`, `--git-common-dir`), not from the current directory.
- **A result that changed between runs** (notebook). A cell silently used a variable left in memory by a cell that
  had since been deleted. Reproduce by restarting the kernel and running top to bottom, then make the dependency
  explicit.
- **A decision that drifted.** When behaviour someone approved seems to have changed, read and cite the record of the
  decision before changing the area, so the fix does not undo it.
