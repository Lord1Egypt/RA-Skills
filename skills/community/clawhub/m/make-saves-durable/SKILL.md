---
name: make-saves-durable
description: Designs saves, autosave, exports, recovery and shared-data updates so a crash, a full disk or two writers cannot lose work. Use when writing code that saves, exports, syncs or updates files or records, when reviewing such code, or when users report lost or corrupted data.
---

# Make saves durable

Identify the last recoverable state and the operation that makes the next state durable, and keep the recoverable copy
intact until that operation finishes. Reuse the project's atomic-write or transaction helpers; with a database, use a
transaction. This holds for documents, a service's records and long data jobs alike.

## The work

- **One file.** Write a temporary file in the same directory, flush and sync it, rename it over the target (atomic on
  one filesystem), then sync the directory. Give each new export a fresh destination, enforce that when publishing,
  and never write over the original input.
- **Several files.** Sync the data first, then publish the one record that refers to it (an index, a manifest, a
  "latest" pointer). Delete old data only after that record is durable.
- **Shared state.** Lock or use a transaction around the whole read, validate and update, and check a revision or
  identity so a stale edit is rejected. A background save marks only the revision it captured as saved.
- **Uncertain success** (a timeout on a payment or an upload). Journal the request or give it a stable key, and return
  the committed result on retry. Compare content before treating a retry as the same operation.
- **Long jobs.** Write checkpoints as you go, each complete or absent, so a rerun resumes instead of restarting or
  reading a half-written file.
- **Recovery.** Offer it the next time the program starts. Keep unsaved drafts apart from the last explicit save.

## Traps

- Reliable hardware does not replace drafts, durable writes or locks.
- Never show "saved" before it is true. On failure, say what failed and keep the edits.
- If cleanup or a refresh fails after publishing, the save must still be recognisable, so a retry cannot duplicate it.

## Done when

On disposable data you interrupted just before and just after publishing (an injected full-disk error, or killing only
the isolated test process) and interleaved two writers, then checked the final state and a reload. The old file is
still readable after a failed write, and its contents, not just its existence, are right.

## Read more

- [references/failure-injection.md](references/failure-injection.md): when writing the interruption tests.
- [references/platform-notes.md](references/platform-notes.md): when the sync or rename calls depend on the operating
  system or storage (Linux, macOS, Windows, network folders).
