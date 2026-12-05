# Mirrored folders

The owner may mirror a local folder with a Disk folder. Adding or removing a mirror is the owner's.

- `mirrors list` shows the pairs, `mirrors status` what the next sync would send, and `mirrors preview <id> --json`
  the plan without changing anything.
- `mirrors sync <id>` copies changes both ways. A text file edited on both sides in different places is merged
  (`merged`).
- Any other file changed on both sides comes back under `conflicts` and stays as it is:
  `mirrors conflicts show <id> <path> --json` gives the three versions and the conflicting lines. Ask the owner which
  to keep, then run `mirrors conflicts resolve <id> <path> --keep local|disk|both`.
- A sync stops before 45 s with `meta.complete: false` and `stopped: true`; follow its `next`. A whole-Disk listing
  goes on where it stopped, so run it again. When `next` asks for a longer `--timeout`, the listing does not fit an
  agent's run: ask the owner to run it in a terminal.
