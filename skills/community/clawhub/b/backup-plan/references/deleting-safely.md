# Deleting safely

## The order

1. Say why it's going, and who agreed. "Unused" is an observation. Check whether it's being kept for a reason, is worth money, or is needed for tax or legal records.
2. List the exact items by ID, with a count. A name or a date range is a way to find them, never the thing you delete by.
3. Find what depends on them. Other records, files, redirects, scheduled jobs, connected apps, copies on people's devices.
4. Copy them somewhere the same login can't delete. In a small group, an export in the owner's own storage will do.
5. Read the copy back. Every ID on the list is in it, it opens, and a few items picked at random match the original in full.
6. Check for late writes. If anything changed since the copy, copy again.
7. Make sure you have the owner's yes. If they asked for this deletion and your list matches what they described, you do. Ask once if the count or the meaning differs, or if no copy will be kept and they haven't already agreed to that, showing the count, some examples and what can't be undone. A vague yes isn't enough. "Tidy up the old records" doesn't approve deleting 400 of them.
8. Where you can, switch it off or hide it first and wait. Agree how long.
9. Delete only the listed IDs. Do a few, check, then the rest.
10. Look again. The items have gone, the totals next to them haven't moved, and whatever used them still works.
11. Set the date for the copy to go too.

If the owner has already said they don't want a copy kept, skip steps 4 to 6.

## Special cases

Bulk clean-up jobs. The job that deletes must refuse to run when the job that archives reported a problem, saved fewer items than expected or didn't run. Test that by making the archive step fail on purpose.

Test data. Delete it by the IDs you recorded when you made it. Follow it into every system it reached, such as accounts, mailing lists and reports.

Data that syncs. A deleted record can come back from a device that was offline. Check a device that was closed at the time.

Code. Before removing a branch, note the full commit ID and keep a tag or a bundle of it. Git eventually clears commits that nothing points to, so the ID alone isn't a copy. "Not merged" can be wrong when changes were squashed, so compare the files. Confirm that uncommitted and ignored files, such as local settings, aren't the only copies.

Accounts and subscriptions. Before closing one, list what it still provides, such as phone numbers, domains, sender addresses, sign-ins for other services and saved exports. Check for a balance owed to you. Download the final export and open it first.

Websites. Keep the files, the database, the uploads and the form entries. Put redirects in place the same day.

Personal data. A person's right to have their data removed can apply to copies as well. Ask whoever handles privacy what goes, what must be kept and for how long.

## Keep the power to destroy out of reach

Everyday work shouldn't use a login that can delete backups, databases or whole projects. Give that to a separate login which the owner controls. A rule in a prompt asks the agent not to. A login without the permission means it can't.
