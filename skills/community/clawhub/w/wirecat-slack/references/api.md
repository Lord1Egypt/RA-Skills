<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Slack API

Every operation of the Slack API this CLI offers is a command of its own. Read only the group
you need: `slk skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| admin, part 1 of 3: `apps-approve` to `emoji-list` | `slk skill show api-admin-1` | 21 | 9 | 10 | 2 |
| admin, part 2 of 3: `invite-requests-approve` to `users-set-expiration` | `slk skill show api-admin-2` | 25 | 9 | 12 | 4 |
| admin, part 3 of 3: `users-set-owner` to `users-set-regular` | `slk skill show api-admin-3` | 2 | 0 | 2 | 0 |
| api | `slk skill show api-api` | 1 | 1 | 0 | 0 |
| apps | `slk skill show api-apps` | 8 | 5 | 2 | 1 |
| auth | `slk skill show api-auth` | 2 | 1 | 0 | 1 |
| bots | `slk skill show api-bots` | 1 | 1 | 0 | 0 |
| calls | `slk skill show api-calls` | 6 | 1 | 4 | 1 |
| chat | `slk skill show api-chat` | 10 | 2 | 6 | 2 |
| conversations | `slk skill show api-conversations` | 18 | 5 | 10 | 3 |
| dialog | `slk skill show api-dialog` | 1 | 0 | 1 | 0 |
| dnd | `slk skill show api-dnd` | 4 | 2 | 2 | 0 |
| emoji | `slk skill show api-emoji` | 1 | 1 | 0 | 0 |
| files | `slk skill show api-files` | 9 | 4 | 2 | 3 |
| migration | `slk skill show api-migration` | 1 | 1 | 0 | 0 |
| pins | `slk skill show api-pins` | 3 | 1 | 1 | 1 |
| reactions | `slk skill show api-reactions` | 4 | 2 | 1 | 1 |
| reminders | `slk skill show api-reminders` | 5 | 2 | 2 | 1 |
| search | `slk skill show api-search` | 1 | 1 | 0 | 0 |
| stars | `slk skill show api-stars` | 3 | 1 | 1 | 1 |
| team | `slk skill show api-team` | 5 | 5 | 0 | 0 |
| usergroups | `slk skill show api-usergroups` | 7 | 2 | 4 | 1 |
| users | `slk skill show api-users` | 10 | 7 | 3 | 0 |
| views | `slk skill show api-views` | 4 | 0 | 4 | 0 |
| workflows | `slk skill show api-workflows` | 3 | 0 | 3 | 0 |