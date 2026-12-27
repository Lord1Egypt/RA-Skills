---
name: sql-review
description: >-
  Pre-commit review of uncommitted SQL against a catalog of antipatterns that cause real production incidents, reporting BLOCKER / WARN / INFO with file-and-line citations and a fix per finding. Never edits SQL. Use this skill whenever the user says "/sql-review", "review my SQL", "review the SQL diff", "lint the SQL", "check my SQL changes", "SQL pre-commit check", "audit my stored proc", or "any SQL antipatterns in this diff" - even if they do not name the skill. Distinct from code-review (general review) - this carries the SQL-specific incident patterns.
---

# SQL Review

Check changed T-SQL against 17 patterns that have caused production incidents, and report findings the user can act on. The catalog is fixed; adding a check is an edit to this skill, not something to improvise during a review. In a mixed diff, only the `.sql` files belong here; the rest goes to [`code-review`](../code-review/SKILL.md) if installed.

## Limits

- **Report before editing.** Deliver the report, ask which findings to fix, and wait. "Fix them all" given up front authorizes the fixes, but the report still comes first. SQL often reaches production in one irreversible deployment, so the user decides what changes.
- **Never run SQL from the diff against any database**, not even to confirm a finding. This is a static review; the evidence is the quoted line.
- **Stay in scope.** Fixing the same pattern across the repo's older procedures is a separate tracked task, because it ripples through deploy pipelines.

## Workflow

1. Collect the changed `.sql` files: staged, unstaged and untracked, or the range the user named (`git diff <range> -- '*.sql'`). If there are none, report "No uncommitted SQL changes found (checked staged, unstaged, untracked)" and ask whether they meant a committed range.
2. Set the scope per file. Review a **new file** in full. In a **modified file**, review only the changed hunks; older antipatterns outside them get one footer line with a count and an offer of a full-file audit.
3. Run all 17 checks. Searching for the pattern finds candidates; read the whole procedure or batch around each one before reporting it.
4. Write the report and offer the fixes.

## What earns a finding

- **`BLOCKER`**: would cause a production incident, such as lost data, a masked error, injection, a growing table with no index, or broken transaction handling.
- **`WARN`**: a likely bug or maintenance hazard.
- **`INFO`**: hygiene or convention.

Every finding quotes the offending SQL verbatim with `file:line`. A `BLOCKER` or `WARN` also states its incident in one sentence, *this state → this outcome* ("first deadlock under load → the procedure gives up and the rows are never written"). If that sentence can't be written after reading the procedure, demote the finding one level. Zero findings is a valid result.

Context that changes the verdict:

- `NOLOCK` in a read-only reporting procedure is its legitimate use when approximate figures are acceptable: `INFO`, and `WARN` only when the figures have to be exact.
- `@retry` with no `WHILE` may feed a `GOTO` retry loop. Report it only when nothing reads the variable.
- A new table with no index that is a small lookup table seeded in the same diff is `WARN`, because the incident needs growth under concurrent writes.

## What to check

The severity is the starting point; the context rules above can lower it.

| # | Severity | Finding | Fix |
| --- | --- | --- | --- |
| 1 | BLOCKER | `sp_send_dbmail` inside a `CATCH`. A login without `EXECUTE` on it raises a permission error that replaces the real one. | `;THROW;`, or write to a local error table. Keep mail out of operational procedures. |
| 2 | BLOCKER | Broken retry: `@retry` is declared, and usually decremented in the `CATCH`, but no loop reads it. It looks like deadlock handling and gives up on the first deadlock. | Restore `WHILE @retry > 0` around the `TRY`/`CATCH`, or delete the variable. |
| 3 | BLOCKER | A `CATCH` with no `THROW`, `RAISERROR` or insert into an error log. | End it with `;THROW;`, or document why the error is suppressed. |
| 4 | BLOCKER | `BEGIN TRANSACTION` with no `TRY`/`CATCH` that checks `XACT_STATE()`. An error leaves the transaction open on the connection. | Commit at the end of the `TRY`; in the `CATCH`, `IF XACT_STATE() <> 0 ROLLBACK TRANSACTION; THROW;`. |
| 5 | INFO | Vestigial control-flow comments, such as `-- end while loop` with no `WHILE`. They suggest a refactor removed something. | Restore the missing code or delete the comment. If a lost retry loop is behind it, report #2. |
| 6 | BLOCKER | New `CREATE TABLE` with no primary key, clustered index or other index in the diff or a sibling file. The heap table-scans, then deadlocks as it grows. | `PRIMARY KEY CLUSTERED` on the natural id, or a clustered index on the column the writing procedures filter by. |
| 7 | BLOCKER on a new table, else WARN | Parameter wider than its target column (`VARCHAR(50)` into `VARCHAR(3)`): silent truncation, or error 8152 depending on `ANSI_WARNINGS`. | Match the widths, or truncate explicitly at the boundary. |
| 8 | BLOCKER on a new table, else WARN | Implicit conversion in a `JOIN` or `WHERE` that defeats the index. | Match the parameter type to the column. If they must differ, cast the parameter, not the column. |
| 9 | BLOCKER | Dynamic SQL with concatenated values passed to `EXEC()`. | `sp_executesql` with a parameter list. |
| 10 | WARN; BLOCKER if it holds a credential | Hardcoded environment values: email addresses, server names, UNC paths, IP addresses, connection strings. | A configuration table, or a parameter from the application. |
| 11 | WARN | Cross-database or linked-server references (`msdb.`, `master.dbo.`, `[srv].db.dbo.`) that need permissions another environment may lack. | Move the call to infrastructure-owned code, or document the required `GRANT` beside it. |
| 12 | BLOCKER | `UPDATE` or `DELETE` with no `WHERE`, or with it commented out. | Add the `WHERE`. If every row is intended, say so in a comment. |
| 13 | BLOCKER when the procedure writes the tables it reads this way, else WARN | `NOLOCK` or `READ UNCOMMITTED` in a write path. | Remove the hint; consider `SNAPSHOT` isolation if blocking was the reason. |
| 14 | BLOCKER in an idempotent-deploy repo, else WARN | `DROP` or `TRUNCATE` with no `IF EXISTS` or `OBJECT_ID` guard. | `DROP TABLE IF EXISTS dbo.X;` (SQL Server 2016+) or an `OBJECT_ID` check. |
| 15 | WARN | New procedure without `SET NOCOUNT ON`. | Make it the first statement. |
| 16 | INFO | Cursor without `READ_ONLY FORWARD_ONLY LOCAL` or `LOCAL FAST_FORWARD`. | Declare it that way. |
| 17 | INFO | New procedure without `GRANT EXECUTE`, where the repo has that convention. | Append the grant to the role the other procedures use. |

Three checks need evidence from outside the changed lines:

- **#7 and #8** need the column definition. Find the table's `CREATE TABLE` in the repo and quote the line. If the DDL isn't there, mark the check `not run — table DDL not available`; don't guess the type.
- **#14** depends on the deploy style. A `Deploy_*.sql` file, or a header comment about re-running, means idempotent deploys, where the second run would fail. If neither style is evident, ask.
- **#17** applies only when at least 4 of the 5 most recently modified `.sql` files in the same directory (all of them, if fewer) grant `EXECUTE` to the same role.

## Output format

```
# SQL review — uncommitted changes

**SQL files changed:** <N> (<S new>, <M modified>)

## Verdict
**Ship / Fix blockers first**
<short summary of the change and its state>

## Blockers (<N>)
### B1. <short title> — `path/to/file.sql:<line>`
**Evidence:** `<offending SQL, quoted verbatim>`
**Why:** <this state → this production outcome>
**Fix:** <concrete recommendation>

## Warnings (<N>)
### W1. <same shape as B1>

## Info (<N>)
- `path:line` — `<quoted SQL>` — <one-liner>

## Summary
- BLOCKER: <count>
- WARN: <count>
- INFO: <count>
- Checks: <n>/17 run — <'all' | each check not run, with its reason>
<if any: N pre-existing antipatterns outside the diff, not reported; full-file audit available on request>

## Fixes I can apply
I can apply any of: B1, B2, W1. Which? (or "all", or "none")
```

A check you could not perform is listed as `not run`, never left out.
