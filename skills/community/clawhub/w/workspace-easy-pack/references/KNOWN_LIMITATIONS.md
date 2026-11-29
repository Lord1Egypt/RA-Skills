# Known Limitations

Three limits are known in v0.1.0. They are listed here so you can judge whether
the tool fits a given job.

## 1. Concurrent writes are not atomic (time-of-check / time-of-use)

Output paths are validated first and written afterwards. Checking a path and
writing to it are separate steps, so another process that replaces a component
in between can make the write land where the check did not look.

- Write `--output`, `--target`, `--restored` and `--report` into a directory you
  control.
- Avoid shared, world-writable or actively rewritten directories.
- Restore builds a staging directory and renames it at the end, which narrows
  this window but does not remove it.

## 2. Credential detection is incomplete

Screening is heuristic and best-effort. Recognised shapes are excluded as whole
files, but no pattern list is complete: some widely used formats are not
recognised today (for example `github_pat_`, `sk_live_` and `npm_` tokens), and
bespoke secrets or private non-credential content are not covered at all.

- Always review `excluded_files` and inspect the archive contents before sharing.
- Treat a clean report as risk reduction, not as proof that the archive is safe
  to publish.

## 3. macOS: symlinked system paths may be unusable

The CLI refuses any output path whose existing components include a symbolic
link, and never follows one. On macOS both `/var` — including the default
temporary directory `/var/folders/...` — and `/tmp` are symbolic links, so writes
there are refused with `unsafe_output_path` (exit 2). The bundled test suite
fails for the same reason unless `TMPDIR` points at a real directory.

- Use a real path under your home directory for `--output`, `--target`,
  `--restored` and `--report`.
- When running the tests, set `TMPDIR` to a directory without symlinked
  components.
