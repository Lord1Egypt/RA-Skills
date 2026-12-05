<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Basic, part 3

## Contents

- `leads-get`
- `leads-list`
- `leads-update`
- `meetings-create`
- `meetings-delete`
- `meetings-get`
- `meetings-list`
- `meetings-update`
- `notes-create`
- `notes-delete`
- `notes-get`
- `notes-list`
- `notes-update`
- `owners-get`

## `hubspot api leads-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/leads/{leadsId}`, effect: read
- Permission keys: `leads.show`

| Flag | Required | What |
|---|---|---|
| `--leads-id <value>` | yes | leadsId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api leads-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/leads`, effect: read
- Permission keys: `leads.list`
- Pages: cursor: send `after` (query), read the next one from `paging.next.after`; items in `results`; page size in `limit` (query)

| Flag | Required | What |
|---|---|---|
| `--after <value>` | no | The paging cursor token of the last successfully read resource will be returned as the \`paging.next.after\` JSON property of a paged response containing more results. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--limit <value>` | no | The maximum number of results to display per page. |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. Usage of this parameter will reduce the maximum number of objects that can be read by a single request. |
| `--all` | no | read every page, as the API pages it |

## `hubspot api leads-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/leads/{leadsId}`, effect: write
- Permission keys: `leads.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--leads-id <value>` | yes | leadsId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/meetings`, effect: write
- Permission keys: `meetings.write`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/meetings/{meetingId}`, effect: destructive
- Permission keys: `meetings.delete`

| Flag | Required | What |
|---|---|---|
| `--meeting-id <value>` | yes | meetingId |

## `hubspot api meetings-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/meetings/{meetingId}`, effect: read
- Permission keys: `activities.list`

| Flag | Required | What |
|---|---|---|
| `--meeting-id <value>` | yes | meetingId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api meetings-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/meetings`, effect: read
- Permission keys: `activities.list`
- Pages: cursor: send `after` (query), read the next one from `paging.next.after`; items in `results`; page size in `limit` (query)

| Flag | Required | What |
|---|---|---|
| `--after <value>` | no | The paging cursor token of the last successfully read resource will be returned as the \`paging.next.after\` JSON property of a paged response containing more results. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--limit <value>` | no | The maximum number of results to display per page. |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. Usage of this parameter will reduce the maximum number of objects that can be read by a single request. |
| `--all` | no | read every page, as the API pages it |

## `hubspot api meetings-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/meetings/{meetingId}`, effect: write
- Permission keys: `meetings.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--meeting-id <value>` | yes | meetingId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/notes`, effect: write
- Permission keys: `notes.write`, `activities.create`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/notes/{noteId}`, effect: destructive
- Permission keys: `notes.delete`

| Flag | Required | What |
|---|---|---|
| `--note-id <value>` | yes | noteId |

## `hubspot api notes-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/notes/{noteId}`, effect: read
- Permission keys: `activities.list`

| Flag | Required | What |
|---|---|---|
| `--note-id <value>` | yes | noteId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api notes-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/notes`, effect: read
- Permission keys: `activities.list`
- Pages: cursor: send `after` (query), read the next one from `paging.next.after`; items in `results`; page size in `limit` (query)

| Flag | Required | What |
|---|---|---|
| `--after <value>` | no | The paging cursor token of the last successfully read resource will be returned as the \`paging.next.after\` JSON property of a paged response containing more results. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--limit <value>` | no | The maximum number of results to display per page. |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. Usage of this parameter will reduce the maximum number of objects that can be read by a single request. |
| `--all` | no | read every page, as the API pages it |

## `hubspot api notes-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/notes/{noteId}`, effect: write
- Permission keys: `notes.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--note-id <value>` | yes | noteId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api owners-get [options]`

- What: Retrieve a specific owner by ID
- Call: `GET /crm/owners/2026-03/{ownerId}`, effect: read
- Permission keys: `users.show`

| Flag | Required | What |
|---|---|---|
| `--owner-id <value>` | yes | The unique identifier of the owner to retrieve. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--id-property <value>` | no | Specifies which property to use for identifying the owner. Valid values are 'id' or 'userId'. Defaults to 'id'. |
