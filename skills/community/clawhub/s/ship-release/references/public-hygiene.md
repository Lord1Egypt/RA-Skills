# Before anything becomes public

Anything pushed stays in history. Check before the first push, not after.

## Search the tree and the history

- Secrets: keys, tokens, passwords, private URLs. Use a secret scanner over every commit on every branch, not only the
  tip.
- Identity leaks: machine and host names, internal addresses and ports, home-directory paths, usernames, email
  addresses and tool metadata in commit author lines or trailers.
- Private writing: quotes from private conversations, internal ticket references and message numbers. State decisions
  in neutral words instead.
- Binary files: images, PDFs, archives and build output can hold paths, names or metadata. Open them or strip them.
- Licences: every bundled dependency, font and icon has its licence and notice included.

## Order

1. If the repository is private or mixed, stage the candidate in a disposable copy of the public history, not in the
   private repository.
2. Run the checks there. Read the final file list.
3. Test a fresh clone of the candidate in a clean environment (a new directory, a container or a spare machine).
4. Only then push, with the go of whoever owns the release.

## If something leaks

If it is not pushed yet, fix it and run the checks again. If it is already public, treat the secret as compromised
(rotate it) and decide with whoever owns the project whether to rewrite history. That is their call, not yours.
