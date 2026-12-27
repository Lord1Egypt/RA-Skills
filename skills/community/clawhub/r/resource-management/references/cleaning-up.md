# Cleaning up safely

Caches and build output that can be rebuilt need no approval once you've checked nothing is using them. Deleting anything else for good does, unless the owner has already given it for this kind of thing. One clear list with sizes is easier to answer than twenty questions.

## At the end of any job

- Whoever makes a file, copy, test record or process decides when it goes, at the time they make it.
- Remove what the task created, using the list of what it created. Finding test data by name misses some and catches real records.
- Age doesn't prove something is finished. Check it isn't in use, isn't the only copy and isn't something the owner is keeping.
- Stop only the processes this task started.
- An unused licence, account, domain or credit may still be worth money. List it for the owner and leave it open.

## A disk that is nearly full

1. Measure free space and how fast it's falling, so you know whether you have minutes or days.
2. Find what grew. Compare folder sizes with an earlier reading, or look at what was written in the last day. Include logs, databases and temporary folders. Files deleted while a program still holds them open keep their space until it lets go.
3. Stop the writer if it belongs to this task. If it doesn't, tell whoever owns it.
4. Free what can be rebuilt first. Download caches, build output, and packages in old working copies. Check nothing is using them.
5. Then deal with old copies, using the backup steps below.
6. After a disk has been completely full, look for small files that are now empty. A program saving its settings at that moment may have left a blank file, and freeing space won't bring it back.
7. Fix whatever filled it, and check again in a few days.

Test restores, compression and shrinking a database all need free space, sometimes more than the data itself. Do them on another disk, or after the first space is back.

Deleting rows from a database often leaves the file the same size. The space is reused inside it, and giving it back to the disk is a separate step that may lock the database, so agree a time for it.

## Keeping backups clean

Decide with the owner how far back they may need to go, and how much they can afford to lose. Then write one rule for each kind of copy.

| Copy | Where it goes | When it goes |
|---|---|---|
| Regular backup, kept away from the original | Separate storage | Fewer as they age, such as daily, then weekly, then monthly |
| Quick copy beside the live system | Same machine | A few days, when the separate copy goes back further |
| Copy made before one change | Named after the change, with an end date | When the change has proved itself and a later regular backup covers it |
| Final copy of something retired | The owner's own storage | When the owner says, or a legal period ends |

Before removing an old set

1. confirm a newer copy exists, covers the same things and has been restored successfully
2. list exactly what will go, with sizes and dates
3. check nothing live reads from that folder
4. get the owner's yes, unless they've already said the old ones can go or the rule covers it. Then just delete them, without copying them first or moving them to another disk
5. delete that list only, then read back what's left and confirm the newest good copy still opens

Never let the clean-up run if last night's backup failed. Always keep the newest good copy, whatever its age.

Look also for copies nobody counted. A tool that changed format may have left its old files behind, and a service that moved may have left a full set on the old machine. Check from outside that no backup can be downloaded from a public address.

## A clean-up job you can trust

- It works from an exact list or a narrow pattern inside named folders. It never follows links out of them.
- It matches whole paths. A loose match on `shop` also protects, or deletes, `shop-old` and `workshop`.
- It checks for use just before removing. Look at open files, running programs and anything modified recently.
- It lists what it would do, does nothing without a separate switch, and records every deletion.
- It reports what it skipped, why, and how big it was.
- It leaves anything it doesn't recognise.
- After switching off a job, look at its output folder a day or two later. The control panel can say it's gone while the machine still runs it.

## Leftovers to look for

- Working copies of a code project, each with its own downloaded packages
- Screenshots, recordings and exports from testing
- Browsers, servers and watchers started for a check
- Test accounts, orders, contacts, files and messages, in every system they were copied to
- Scheduled jobs for something that has finished
- One-off jobs set with a day and month but no year, which run again next time that date comes round
