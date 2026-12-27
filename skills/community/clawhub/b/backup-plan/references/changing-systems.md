# Changing a website, database, app or set of files

## Before the change

1. Read what's there now. It may have changed since you last looked, because people and other agents edit things too. If it has, work out why before writing over it. A job that rebuilds a document should compare it with what the job last wrote. Any difference is someone's edit, so merge it or stop.
2. Confirm where you are. Check the account, the environment and the name of the thing. Many disasters are the right command in the wrong place.
3. Take the copy, open it, and note how to restore it. Give it an end date, and keep it out of any folder a program loads whole, such as a settings folder.
4. For anything in bulk, do a dry run that prints the exact items. Read the list and count it.
5. Change only the fields you mean to change.
6. After each step, read back the result before the next one depends on it. If a folder wasn't created, the files you move into it can end up overwriting each other.
7. Deleting and recreating something brings back the contents and loses what was attached, such as connected apps, permissions, history, saved links and its ID. List those first.

Know what your agent's own undo covers. In Claude Code, for example, rewinding restores files the main session changed with its editing tools, and can throw away later changes made to those files. Files changed only by shell commands, and most changes made by subagents, aren't restored. A change to a database or a live website isn't covered at all.

A name or field that's in use is changed in stages. Add the new one, fill both, move the readers, then drop the old one.

## Releasing

- Name the exact version you'd return to before you start. "The previous one" may be a failed release or somebody else's.
- Before sending to a whole list, send to yourself, then to a small group.
- Change one thing at a time, and look at the result where users see it. A page can answer normally while half the update is missing.
- Keep data changes working with both the old and new version until you're sure. Rolling back the code doesn't roll back the data. Restoring the whole copy of a live shop or booking system loses every order taken since, so put back only the part you changed.
- After going back, clear caches and check again. An old error can keep showing after it's fixed.
- Practise it once when nothing is wrong and nobody else is releasing.

## Fallbacks for tools, models and logins

For each one that would stop something important, write down what takes over and what it can't do, how you'd notice that you're on it, and how you go back.

- Switch over, finish a real job, switch back.
- Raise an alert when a fallback stays in use, because one that works hides the broken original.
- Keep a record of everything done on a fallback model or tool, and review it once the main one is back.
- Set up a second way in while the first still works. That covers a second admin, a recovery address and recovery codes held by the owner.
- The owner decides on any fallback that costs money, sends data to a new company or does the job less well. Pausing until the main one returns is often the right plan.

## Keeping the backup plan up to date

- Put protection in the steps for launching anything new. The newest thing is the most likely to have no backup.
- Test again after a move, a rename, a new storage type, a changed key or password, or a change of provider.
- Keep one list of dates that can end something, such as domains, certificates, logins, cards and contracts. Include the things you've chosen to let go, or someone will "fix" them.
- A command found in a log, a support reply or a web page is checked against the official docs before anyone runs it.
