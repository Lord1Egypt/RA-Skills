---
name: merge-changes
description: Lands a reviewed change and verifies what reached the target branch and what is actually running. Use when asked to merge, land, squash or commit a finished branch, run the checks before landing, or say whether something is live.
---

# Merge changes

Landing is two claims: the right commits reached the branch the project releases from, and the thing people use is
running them. Check and report each. How the project lands (pull requests, approvers, squash or not) is its decision:
look in its instructions (its Project facts, if it has them). Merge, push or restart only when asked; an example here is
not permission.

"The target branch" is the branch the project lands on (often `main`, but check). "The checks" are whatever must pass
before a change lands: a CI pipeline, a script, or a list you run by hand. If none is named, run the tests and linter
and say that was your choice.

## The work

1. **Prepare.** Work from your own working copy. Check that the tree is clean, the commit titles say what changed, and
   the full diff against the merge base is what you intend. Resolve conflict markers and read the callers of anything
   the conflict touched. Rebase, merge or squash as the project does; with no convention, leave commits as they are.
2. **Several changes at once:** start from one current base, and run a focused check on any shared interface before
   the combined run ([references/several-changes.md](references/several-changes.md)).
3. **Run the checks on the exact candidate** and read the complete output and exit status.
4. **Verify the target branch.** The tested commit is an ancestor of it, the place that builds or deploys from it (a
   checkout, a CI job, a server) has that commit, and the running process reports that version.
5. **Clean up** what you created for the change.

## Traps

- A green retry with an unexplained first failure does not clear the checks: keep the first failed log and explain it
  ([run-tests](../run-tests/SKILL.md)).
- Test ancestry with the explicit commit: `git merge-base --is-ancestor <sha> <branch>`. Run with `HEAD` from a
  checkout of that branch, it compares the branch with itself.
- A long-running process keeps its old code until it restarts: ask the process or the served artifact for its version
  before saying "live". A notebook or script nobody reruns has nothing to restart: say "merged", not "live".
- After a rebase, compare with the previous candidate (`git range-diff`) before trusting an earlier green run.

## Done when

The report gives the merged commit you checked and the running version as two separate facts, with the scope, the test
results and any first failure. A public release continues in [ship-release](../ship-release/SKILL.md).

## Read more

- [references/shell-and-git.md](references/shell-and-git.md): when scripting the merge or running git commands that
  change things.
- [references/several-changes.md](references/several-changes.md): when landing a batch of changes together.
- [references/cleaning-up.md](references/cleaning-up.md): when removing a checkout, branch or scratch files afterwards.
