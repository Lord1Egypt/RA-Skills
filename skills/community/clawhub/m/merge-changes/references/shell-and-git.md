# Shell and Git recipes

- In a script that changes things, start with `set -euo pipefail` and stop when a claim fails. When you log through a
  pipe, keep the checks' own exit status (for example `${PIPESTATUS[0]}`), not the logger's.
- Address the working copy explicitly: `git -C <path> ...` or `cd <path> && ...`, on every mutating command. Inspect
  `git log --oneline <target>..HEAD` and the intended diff before pushing. Search for conflict markers after a
  three-way patch.
- Validate a computed path before a destructive command, a recursive copy or a sync. Check that it lies inside the
  expected directory. A variable that is set but empty passes `set -u`, and `rm -rf "$dir/"` then points at the root.
- Let running scripts finish before you edit them in place. An atomic replacement can publish a new version without
  changing the bytes a running job is reading.
