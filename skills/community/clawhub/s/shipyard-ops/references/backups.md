# Backups of the app's data

A backup is a copy of your users' data you keep outside the live database, so a mistake or a deleted table is not the end.

## Know this first

- **Backups contain your users' personal data** (emails, anything they typed). They stay on the student's own computer, never in the app's repo, never emailed or uploaded to a chat. The folder is private to their user account. Keep them as long as needed and delete old ones.
- Supabase's paid Pro plan takes automatic daily backups of the database. The free plan does not. For an app with real users, Pro (about $25 a month) is the real safety net; this export is the free extra copy.
- **Uploaded files are in neither.** Supabase's backups do not include what is in Storage (https://supabase.com/docs/guides/platform/backups), and this export saves tables only. It says so when the project has files, and prints the command that copies them.

## Make one

`node "${CLAUDE_PLUGIN_ROOT}/scripts/backup-export.mjs" <appDir>`

It saves every table the app lists as user data, plus profiles and the tables from added modules, one JSON file each, with a `manifest.json` (row counts, project id, database version). Folder: `~/.shipyard/backups/<app>/<date and time in UTC>/`. It prints the folder; read it to the student with the privacy warning. It needs the Supabase access token in the keys file (already there after setup). Never open or print the backup files in the chat, `manifest.json` included. The secrets guard blocks reading anything under `~/.shipyard/backups/` (reading, searching, `cat`, `jq`, `node -e`); listing folder names with `ls` and deleting old ones with `rm` still work, and the script prints the row counts itself.

The sign-in list is saved too: ids, emails, sign-up dates and whether the email was confirmed. No passwords, phone numbers, names or profile data. `--no-auth` leaves it out, but then the backup cannot be loaded into a new project, because every row belongs to an account.

If the student's home folder is itself a git repository (some people keep their dotfiles there), the script refuses unless that repository ignores `~/.shipyard/`. It prints the one line to add to `~/.gitignore`.

Run one before: a database change, a big launch step, or deleting anything.

## Restore

1. Stop and ask the student what exactly was lost and when. Putting old data back replaces newer changes in the same rows.
2. If the project is gone, make a new one first: `provision-supabase.mjs <appDir>` creates the tables.
3. Look, without changing anything: `node "${CLAUDE_PLUGIN_ROOT}/scripts/backup-restore.mjs" <appDir> --dry-run` (it takes the newest backup; add the folder for another one). It shows the numbers in the backup and in the database.
4. If the database already has data, make a new backup of how it is now, tell the student what will happen (rows in the backup go back to their old version, rows that are not in it stay, nothing is deleted), and get a yes. Then run it with `--overwrite`. For an empty database leave that out.
5. Run it. It makes the sign-in accounts again with their old ids (nobody gets an email), loads the tables in the right order and says how many rows are back in each. If it stops because people signed up again since the backup, read its message to the student: `--link-by-email` is safe only when sign-ups need a confirmed email.
6. Run `verify.mjs <appDir>`, open the app, and tell people to use "Forgot password" once.

Never open the backup files: they hold users' personal data, the guard blocks it, and the script prints numbers only.

## Habits

- Check `ops-status.mjs` for the date of the last backup. Over a month old with active users? Suggest a new one.
- Old backups pile up: list the folder and offer to delete the oldest ones. Deleting is the student's call.
- Never copy backups into a cloud folder that is shared with others.
