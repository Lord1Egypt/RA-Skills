<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Slack API: admin, part 2

## Contents

- `invite-requests-approve`
- `invite-requests-approved-list`
- `invite-requests-denied-list`
- `invite-requests-deny`
- `invite-requests-list`
- `teams-admins-list`
- `teams-create`
- `teams-list`
- `teams-owners-list`
- `teams-settings-info`
- `teams-settings-set-description`
- `teams-settings-set-discoverability`
- `teams-settings-set-name`
- `usergroups-add-channels`
- `usergroups-add-teams`
- `usergroups-list-channels`
- `usergroups-remove-channels`
- `users-assign`
- `users-invite`
- `users-list`
- `users-remove`
- `users-session-invalidate`
- `users-session-reset`
- `users-set-admin`
- `users-set-expiration`

## `slk api admin invite-requests-approve [options]`

- What: admin\_inviteRequests\_approve — write (POST /admin.inviteRequests.approve)
- Call: `POST /admin.inviteRequests.approve`, effect: write
- Body: `AdminInviteRequestsApproveRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin invite-requests-approved-list [options]`

- What: admin\_inviteRequests\_approved\_list — read (GET…
- Call: `GET /admin.inviteRequests.approved.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | no | ID for the workspace where the invite requests were made. |
| `--cursor <value>` | no | Value of the \`next\_cursor\` field sent as part of the previous API response |
| `--limit <value>` | no | The number of results that will be returned by the API on each invocation. Must be between 1 - 1000, both inclusive |

## `slk api admin invite-requests-denied-list [options]`

- What: admin\_inviteRequests\_denied\_list — read (GET /admin.inviteRequests.denied.list)
- Call: `GET /admin.inviteRequests.denied.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | no | ID for the workspace where the invite requests were made. |
| `--cursor <value>` | no | Value of the \`next\_cursor\` field sent as part of the previous api response |
| `--limit <value>` | no | The number of results that will be returned by the API on each invocation. Must be between 1 - 1000 both inclusive |

## `slk api admin invite-requests-deny [options]`

- What: admin\_inviteRequests\_deny — write (POST /admin.inviteRequests.deny)
- Call: `POST /admin.inviteRequests.deny`, effect: write
- Body: `AdminInviteRequestsDenyRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin invite-requests-list [options]`

- What: admin\_inviteRequests\_list — read (GET /admin.inviteRequests.list)
- Call: `GET /admin.inviteRequests.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | no | ID for the workspace where the invite requests were made. |
| `--cursor <value>` | no | Value of the \`next\_cursor\` field sent as part of the previous API response |
| `--limit <value>` | no | The number of results that will be returned by the API on each invocation. Must be between 1 - 1000, both inclusive |

## `slk api admin teams-admins-list [options]`

- What: admin\_teams\_admins\_list — read (GET /admin.teams.admins.list)
- Call: `GET /admin.teams.admins.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--limit <value>` | no | The maximum number of items to return. |
| `--cursor <value>` | no | Set \`cursor\` to \`next\_cursor\` returned by the previous call to list items in the next page. |
| `--team-id <value>` | yes | team\_id |

## `slk api admin teams-create [options]`

- What: admin\_teams\_create — write (POST /admin.teams.create)
- Call: `POST /admin.teams.create`, effect: write
- Body: `AdminTeamsCreateRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin teams-list [options]`

- What: admin\_teams\_list — read (GET /admin.teams.list)
- Call: `GET /admin.teams.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--limit <value>` | no | The maximum number of items to return. Must be between 1 - 100 both inclusive. |
| `--cursor <value>` | no | Set \`cursor\` to \`next\_cursor\` returned by the previous call to list items in the next page. |

## `slk api admin teams-owners-list [options]`

- What: admin\_teams\_owners\_list — read (GET /admin.teams.owners.list)
- Call: `GET /admin.teams.owners.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | team\_id |
| `--limit <value>` | no | The maximum number of items to return. Must be between 1 - 1000 both inclusive. |
| `--cursor <value>` | no | Set \`cursor\` to \`next\_cursor\` returned by the previous call to list items in the next page. |

## `slk api admin teams-settings-info [options]`

- What: admin\_teams\_settings\_info — read (GET /admin.teams.settings.info)
- Call: `GET /admin.teams.settings.info`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | team\_id |

## `slk api admin teams-settings-set-description [options]`

- What: admin\_teams\_settings\_setDescription — write (POST…
- Call: `POST /admin.teams.settings.setDescription`, effect: write
- Body: `AdminTeamsSettingsSetDescriptionRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin teams-settings-set-discoverability [options]`

- What: admin\_teams\_settings\_setDiscoverability — write (POST…
- Call: `POST /admin.teams.settings.setDiscoverability`, effect: write
- Body: `AdminTeamsSettingsSetDiscoverabilityRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin teams-settings-set-name [options]`

- What: admin\_teams\_settings\_setName — write (POST /admin.teams.settings.setName)
- Call: `POST /admin.teams.settings.setName`, effect: write
- Body: `AdminTeamsSettingsSetNameRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin usergroups-add-channels [options]`

- What: admin\_usergroups\_addChannels — write (POST /admin.usergroups.addChannels)
- Call: `POST /admin.usergroups.addChannels`, effect: write
- Body: `AdminUsergroupsAddChannelsRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin usergroups-add-teams [options]`

- What: admin\_usergroups\_addTeams — write (POST /admin.usergroups.addTeams)
- Call: `POST /admin.usergroups.addTeams`, effect: write
- Body: `AdminUsergroupsAddTeamsRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin usergroups-list-channels [options]`

- What: admin\_usergroups\_listChannels — read (GET /admin.usergroups.listChannels)
- Call: `GET /admin.usergroups.listChannels`, effect: read

| Flag | Required | What |
|---|---|---|
| `--usergroup-id <value>` | yes | ID of the IDP group to list default channels for. |
| `--team-id <value>` | no | ID of the the workspace. |
| `--include-num-members <value>` | no | Flag to include or exclude the count of members per channel. |

## `slk api admin usergroups-remove-channels [options]`

- What: admin\_usergroups\_removeChannels — destructive (POST…
- Call: `POST /admin.usergroups.removeChannels`, effect: destructive
- Permission keys: `slack.delete`
- Body: `AdminUsergroupsRemoveChannelsRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-assign [options]`

- What: admin\_users\_assign — write (POST /admin.users.assign)
- Call: `POST /admin.users.assign`, effect: write
- Body: `AdminUsersAssignRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-invite [options]`

- What: admin\_users\_invite — write (POST /admin.users.invite)
- Call: `POST /admin.users.invite`, effect: write
- Body: `AdminUsersInviteRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-list [options]`

- What: admin\_users\_list — read (GET /admin.users.list)
- Call: `GET /admin.users.list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The ID (\`T1234\`) of the workspace. |
| `--cursor <value>` | no | Set \`cursor\` to \`next\_cursor\` returned by the previous call to list items in the next page. |
| `--limit <value>` | no | Limit for how many users to be retrieved per page |

## `slk api admin users-remove [options]`

- What: admin\_users\_remove — destructive (POST /admin.users.remove)
- Call: `POST /admin.users.remove`, effect: destructive
- Permission keys: `slack.delete`
- Body: `AdminUsersRemoveRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-session-invalidate [options]`

- What: admin\_users\_session\_invalidate — destructive (POST…
- Call: `POST /admin.users.session.invalidate`, effect: destructive
- Permission keys: `slack.delete`
- Body: `AdminUsersSessionInvalidateRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-session-reset [options]`

- What: admin\_users\_session\_reset — destructive (POST /admin.users.session.reset)
- Call: `POST /admin.users.session.reset`, effect: destructive
- Permission keys: `slack.delete`
- Body: `AdminUsersSessionResetRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-set-admin [options]`

- What: admin\_users\_setAdmin — write (POST /admin.users.setAdmin)
- Call: `POST /admin.users.setAdmin`, effect: write
- Body: `AdminUsersSetAdminRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `slk api admin users-set-expiration [options]`

- What: admin\_users\_setExpiration — write (POST /admin.users.setExpiration)
- Call: `POST /admin.users.setExpiration`, effect: write
- Body: `AdminUsersSetExpirationRequest`

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
