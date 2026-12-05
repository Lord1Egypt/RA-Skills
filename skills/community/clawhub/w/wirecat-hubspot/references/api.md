<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API

Every operation of the HubSpot API this CLI offers is a command of its own. Read only the group
you need: `hubspot skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| Advanced | `hubspot skill show api-advanced` | 4 | 0 | 0 | 4 |
| Basic, part 1 of 5: `account-info-api-usage-daily-private-apps-list` to `contacts-delete` | `hubspot skill show api-basic-1` | 18 | 7 | 7 | 4 |
| Basic, part 2 of 5: `contacts-get` to `leads-delete` | `hubspot skill show api-basic-2` | 16 | 6 | 6 | 4 |
| Basic, part 3 of 5: `leads-get` to `owners-get` | `hubspot skill show api-basic-3` | 14 | 7 | 5 | 2 |
| Basic, part 4 of 5: `owners-list` to `properties-groups-list` | `hubspot skill show api-basic-4` | 22 | 10 | 7 | 5 |
| Basic, part 5 of 5: `properties-groups-update` to `tickets-update` | `hubspot skill show api-basic-5` | 13 | 5 | 6 | 2 |
| Batch, part 1 of 3: `associations-batch-archive` to `deals-batch-archive` | `hubspot skill show api-batch-1` | 22 | 4 | 12 | 6 |
| Batch, part 2 of 3: `deals-batch-create` to `notes-batch-update` | `hubspot skill show api-batch-2` | 23 | 5 | 14 | 4 |
| Batch, part 3 of 3: `notes-batch-upsert` to `tickets-batch-upsert` | `hubspot skill show api-batch-3` | 14 | 3 | 8 | 3 |
| Search | `hubspot skill show api-search` | 11 | 11 | 0 | 0 |