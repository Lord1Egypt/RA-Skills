# Cleaning up after landing

Remove only what you created for this change (an extra checkout, a temporary branch, scratch files), by the means the
project uses, once all of these hold:

- the tested revision is reachable from the target branch;
- the tree is clean;
- no running process or open handoff needs it;
- the evidence is somewhere durable.

Then:

- Record the path and revision with the evidence, and keep a branch or tag for any revision people still cite.
- If you made the checkout with `git worktree`, remove it with `git worktree remove <path>` from outside it, rather than deleting the folder by hand, so the repository's bookkeeping stays right.
- If work remains there, keep it attached to an active task.
- A clean checkout whose revision never reached the target branch is retired in the same message that reports its
  result, or the message says why it stays.
