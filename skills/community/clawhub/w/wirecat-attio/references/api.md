<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Attio API

Every operation of the Attio API this CLI offers is a command of its own. Read only the group
you need: `attio skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| Activities | `attio skill show api-activities` | 5 | 2 | 2 | 1 |
| Activity records | `attio skill show api-activity-records` | 7 | 2 | 4 | 1 |
| Attributes | `attio skill show api-attributes` | 10 | 4 | 6 | 0 |
| Call recordings | `attio skill show api-call-recordings` | 4 | 2 | 1 | 1 |
| Comments | `attio skill show api-comments` | 3 | 1 | 1 | 1 |
| Emails | `attio skill show api-emails` | 1 | 1 | 0 | 0 |
| Entries | `attio skill show api-entries` | 9 | 3 | 5 | 1 |
| Files | `attio skill show api-files` | 5 | 3 | 1 | 1 |
| Lists | `attio skill show api-lists` | 4 | 2 | 2 | 0 |
| Meetings | `attio skill show api-meetings` | 6 | 2 | 3 | 1 |
| Meta | `attio skill show api-meta` | 1 | 1 | 0 | 0 |
| Notes | `attio skill show api-notes` | 5 | 2 | 2 | 1 |
| Objects | `attio skill show api-objects` | 5 | 2 | 2 | 1 |
| Records | `attio skill show api-records` | 12 | 5 | 6 | 1 |
| Sequences | `attio skill show api-sequences` | 1 | 0 | 1 | 0 |
| SQL | `attio skill show api-sql` | 1 | 0 | 1 | 0 |
| Tasks | `attio skill show api-tasks` | 5 | 2 | 2 | 1 |
| Threads | `attio skill show api-threads` | 2 | 2 | 0 | 0 |
| Transcripts | `attio skill show api-transcripts` | 1 | 1 | 0 | 0 |
| Views | `attio skill show api-views` | 10 | 4 | 4 | 2 |
| Webhooks | `attio skill show api-webhooks` | 5 | 2 | 2 | 1 |
| Workspace blocklist | `attio skill show api-workspace-blocklist` | 3 | 1 | 1 | 1 |
| Workspace members | `attio skill show api-workspace-members` | 2 | 2 | 0 | 0 |