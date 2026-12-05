<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Basic, part 2

## Contents

- `contacts-get`
- `contacts-list`
- `contacts-update`
- `deals-create`
- `deals-delete`
- `deals-get`
- `deals-list`
- `deals-merge`
- `deals-update`
- `emails-create`
- `emails-delete`
- `emails-get`
- `emails-list`
- `emails-update`
- `leads-create`
- `leads-delete`

## `hubspot api contacts-get [options]`

- What: Retrieve a contact
- Call: `GET /crm/objects/2026-03/contacts/{contactId}`, effect: read
- Permission keys: `people.show`

| Flag | Required | What |
|---|---|---|
| `--contact-id <value>` | yes | contactId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api contacts-list [options]`

- What: Retrieve contacts
- Call: `GET /crm/objects/2026-03/contacts`, effect: read
- Permission keys: `people.list`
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

## `hubspot api contacts-update [options]`

- What: Update a contact
- Call: `PATCH /crm/objects/2026-03/contacts/{contactId}`, effect: write
- Permission keys: `people.update`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--contact-id <value>` | yes | contactId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/0-3`, effect: write
- Permission keys: `deals.create`, `crm.assign-others`, `deals.move`, `deals.close`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/0-3/{dealId}`, effect: destructive
- Permission keys: `deals.delete`

| Flag | Required | What |
|---|---|---|
| `--deal-id <value>` | yes | dealId |

## `hubspot api deals-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/0-3/{dealId}`, effect: read
- Permission keys: `deals.show`

| Flag | Required | What |
|---|---|---|
| `--deal-id <value>` | yes | dealId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api deals-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/0-3`, effect: read
- Permission keys: `deals.list`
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

## `hubspot api deals-merge [options]`

- What: Merge two deals with same type
- Call: `POST /crm/objects/2026-03/0-3/merge`, effect: destructive
- Permission keys: `deals.delete`
- Body: `PublicMergeInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/0-3/{dealId}`, effect: write
- Permission keys: `deals.update`, `crm.assign-others`, `deals.move`, `deals.close`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--deal-id <value>` | yes | dealId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/emails`, effect: write
- Permission keys: `emails.write`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/emails/{emailId}`, effect: destructive
- Permission keys: `emails.delete`

| Flag | Required | What |
|---|---|---|
| `--email-id <value>` | yes | emailId |

## `hubspot api emails-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/emails/{emailId}`, effect: read
- Permission keys: `activities.list`

| Flag | Required | What |
|---|---|---|
| `--email-id <value>` | yes | emailId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api emails-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/emails`, effect: read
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

## `hubspot api emails-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/emails/{emailId}`, effect: write
- Permission keys: `emails.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--email-id <value>` | yes | emailId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/leads`, effect: write
- Permission keys: `leads.write`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/leads/{leadsId}`, effect: destructive
- Permission keys: `leads.delete`

| Flag | Required | What |
|---|---|---|
| `--leads-id <value>` | yes | leadsId |
