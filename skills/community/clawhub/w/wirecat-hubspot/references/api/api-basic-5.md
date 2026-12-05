<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Basic, part 5

## Contents

- `properties-groups-update`
- `properties-list`
- `properties-update`
- `tasks-create`
- `tasks-delete`
- `tasks-get`
- `tasks-list`
- `tasks-update`
- `tickets-create`
- `tickets-delete`
- `tickets-get`
- `tickets-list`
- `tickets-update`

## `hubspot api properties-groups-update [options]`

- What: Update a property group
- Call: `PATCH /crm/properties/2026-03/{objectType}/groups/{groupName}`, effect: write
- Permission keys: `fields.write`
- Body: `PropertyGroupUpdate`, required

| Flag | Required | What |
|---|---|---|
| `--group-name <value>` | yes | The name of the property group to update. |
| `--object-type <value>` | yes | The type of object for which the property group is being updated, such as contacts, companies, or deals. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-list [options]`

- What: Read all properties
- Call: `GET /crm/properties/2026-03/{objectType}`, effect: read
- Permission keys: `fields.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of CRM object for which properties are being retrieved, such as 'contacts', 'companies', etc. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--data-sensitivity <value>` | no | Filter properties based on data sensitivity level. Valid values are 'non\_sensitive', 'sensitive', and 'highly\_sensitive'. Defaults to 'non\_sensitive'. |
| `--locale <value>` | no | Specify the locale to retrieve properties in a particular language or regional format. |
| `--properties <value>` | no | A comma-separated list of property names to include in the response. |

## `hubspot api properties-update [options]`

- What: Update a property
- Call: `PATCH /crm/properties/2026-03/{objectType}/{propertyName}`, effect: write
- Permission keys: `fields.write`
- Body: `PropertyUpdate`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of object for which the property is being updated, such as contacts, companies, or deals. |
| `--property-name <value>` | yes | The unique name of the property to update. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/tasks`, effect: write
- Permission keys: `tasks.write`, `activities.create`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/tasks/{taskId}`, effect: destructive
- Permission keys: `tasks.delete`

| Flag | Required | What |
|---|---|---|
| `--task-id <value>` | yes | taskId |

## `hubspot api tasks-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/tasks/{taskId}`, effect: read
- Permission keys: `activities.list`

| Flag | Required | What |
|---|---|---|
| `--task-id <value>` | yes | taskId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api tasks-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/tasks`, effect: read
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

## `hubspot api tasks-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/tasks/{taskId}`, effect: write
- Permission keys: `tasks.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--task-id <value>` | yes | taskId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/tickets`, effect: write
- Permission keys: `tickets.write`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/tickets/{ticketId}`, effect: destructive
- Permission keys: `tickets.delete`

| Flag | Required | What |
|---|---|---|
| `--ticket-id <value>` | yes | ticketId |

## `hubspot api tickets-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/tickets/{ticketId}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--ticket-id <value>` | yes | ticketId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api tickets-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/tickets`, effect: read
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

## `hubspot api tickets-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/tickets/{ticketId}`, effect: write
- Permission keys: `tickets.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--ticket-id <value>` | yes | ticketId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
