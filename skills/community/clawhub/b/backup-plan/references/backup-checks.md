# Backup checks

## What to include

Start from what's live. Ask the hosting account, the database server, the storage account and the domain list what exists, and compare that with what's being copied. Then add what a restore would need.

- The database, uploaded files and settings
- Shared drives. Syncing copies a deletion too, so it isn't a backup. Files may belong to one person's account and go when they leave. Restore a few folders and compare file counts
- Encryption keys, held separately from the data they open
- Records of who has access, scheduled jobs and domain settings
- The agent's own memory, skills, rules, schedules and task history
- Work that only exists on one machine, such as code nobody has pushed
- Work held in memory, which goes when the program stops

## Where the copies are

- Keep one on a different machine and in a different account. If the same login could delete both, one mistake or one stolen key takes the lot.
- Look at the newest copy itself. A schedule that says "on" proves nothing.
- Ask whether the owner could stand to lose everything since that copy.
- Agree how often to test a restore, and do one after anything moves.
- Protect copies as well as the original, because they hold the same private data.

## Taking a good copy

- Use the database's own backup tool. Copying the files of a running database can give you a copy that won't open.
- Check the tool finished as well as its exit code. Many database dumps write a closing line, so look for it.
- If a large database keeps failing over the network, make the copy on its own server first and then move the file.
- SQLite's online backup can start again each time another connection writes to the database, even one in the same program. On a busy one, done in small steps, it may never finish. Copy it in one go or from a snapshot.
- Write to a temporary name and rename it when it's complete, so nobody mistakes half a file for a backup.
- Retry a dropped connection. Don't retry a wrong password.
- Allow one backup of each item at a time, and clear a lock left by a run that was killed.
- A Git bundle of a shallow clone may not clone back on its own. `git bundle verify` can still call it complete, so test by cloning from it. Fetch the full history first, or keep a mirror of the original.

## Testing a restore

1. Restore into an empty, separate place that can't email customers, take payments or write to live systems.
2. Follow the written instructions exactly. Correct them wherever you had to guess.
3. Compare with the original. Use row counts for each table, file counts, the newest record, and a few items opened in full. Differences should be explained by changes since the copy was made.
4. Use it. Sign in, open a page, run a report.
5. Record the date, how long it took, what was compared and anything missing.
6. Remove the test copy. It holds real data.

When a restore fails, check the test place as well. It may have less memory or stricter limits than the live one. Prove that before you call the backup good.

Test every item once. A sample misses the odd one out, and the odd one out is what fails.

## Reporting the state

Use separate words for separate things.

| State | Meaning | What to do |
|---|---|---|
| Good | A recent copy exists and its last restore worked | Nothing |
| Not tested | Copies exist, no restore yet | Test it |
| First one due | It's new, and its first backup hasn't come round | Wait one cycle |
| Late | The newest copy is older than its schedule allows | Find out why today |
| Failed | The last run reported an error | Fix it, keeping the first real error line |
| Couldn't look | The check couldn't reach the storage | Keep the last known facts and let them age. Raise it if it goes on |
| Not covered | It's live and nothing copies it | Add it now |

Treating "couldn't look" as "late" fills the list with false alarms, and people stop reading it. Treating it as "good" is worse.

If one check covers many items, put everything it finds in one report. Count how many it would flag before you switch it on.

Now and then, plant a fault you control and confirm the alert reaches a person.
