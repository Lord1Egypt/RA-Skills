# Rows a package must repeat

Source tests do not cover what packaging can change. Check each row on the package bytes.

- **First run on empty state** (fresh profile, empty database), with save, reopen and recovery where they exist.
- **Upgrade** from the previous release on data with history.
- **Run time:** libraries and files looked up then (image formats, configuration, migrations), anything that
  relaunches itself, arguments handed to the launcher, and any area a late fix touched.
- **Version shown** on every screen or response that shows it (welcome, About, footer), not only the revision.
- **Speed,** if the project tracks it: three runs of the same workflow on the candidate and the previous release, same
  machine and fixture, medians compared ([measure-performance](../../measure-performance/SKILL.md)). A flag is a
  finding, not a block, until the noise is known.
