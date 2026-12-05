<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Batch, part 3

## Contents

- `notes-batch-upsert`
- `properties-batch-archive`
- `properties-batch-create`
- `properties-batch-read`
- `tasks-batch-archive`
- `tasks-batch-create`
- `tasks-batch-read`
- `tasks-batch-update`
- `tasks-batch-upsert`
- `tickets-batch-archive`
- `tickets-batch-create`
- `tickets-batch-read`
- `tickets-batch-update`
- `tickets-batch-upsert`

## `hubspot api notes-batch-upsert [options]`

- What: Create or update a batch of notes by unique property values
- Call: `POST /crm/objects/2026-03/notes/batch/upsert`, effect: write
- Permission keys: `notes.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-batch-archive [options]`

- What: Archive a batch of properties
- Call: `POST /crm/properties/2026-03/{objectType}/batch/archive`, effect: destructive
- Permission keys: `fields.delete`
- Body: `BatchInputPropertyName`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of object whose properties are to be archived. This is a required parameter and identifies the specific object type within HubSpot. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-batch-create [options]`

- What: Create a batch of properties
- Call: `POST /crm/properties/2026-03/{objectType}/batch/create`, effect: write
- Permission keys: `fields.write`
- Body: `BatchInputPropertyCreate`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of CRM object for which the properties are being created, such as contacts, companies, or deals. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-batch-read [options]`

- What: Read a batch of properties
- Call: `POST /crm/properties/2026-03/{objectType}/batch/read`, effect: read
- Permission keys: `fields.list`
- Body: `BatchReadInputPropertyName`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of CRM object for which properties are being retrieved. This is a required path parameter. |
| `--locale <value>` | no | A string specifying the locale to use for the response. This can be used to tailor the response to a specific language or region. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-batch-archive [options]`

- What: Archive a batch of tasks by ID
- Call: `POST /crm/objects/2026-03/tasks/batch/archive`, effect: destructive
- Permission keys: `tasks.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-batch-create [options]`

- What: Create a batch of tasks
- Call: `POST /crm/objects/2026-03/tasks/batch/create`, effect: write
- Permission keys: `tasks.write`, `activities.create`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-batch-read [options]`

- What: Read a batch of tasks by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/tasks/batch/read`, effect: read
- Permission keys: `activities.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-batch-update [options]`

- What: Update a batch of tasks by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/tasks/batch/update`, effect: write
- Permission keys: `tasks.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tasks-batch-upsert [options]`

- What: Create or update a batch of tasks by unique property values
- Call: `POST /crm/objects/2026-03/tasks/batch/upsert`, effect: write
- Permission keys: `tasks.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-batch-archive [options]`

- What: Archive a batch of tickets by ID
- Call: `POST /crm/objects/2026-03/tickets/batch/archive`, effect: destructive
- Permission keys: `tickets.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-batch-create [options]`

- What: Create a batch of tickets
- Call: `POST /crm/objects/2026-03/tickets/batch/create`, effect: write
- Permission keys: `tickets.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-batch-read [options]`

- What: Read a batch of tickets by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/tickets/batch/read`, effect: read
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-batch-update [options]`

- What: Update a batch of tickets by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/tickets/batch/update`, effect: write
- Permission keys: `tickets.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api tickets-batch-upsert [options]`

- What: Create or update a batch of tickets by unique property values
- Call: `POST /crm/objects/2026-03/tickets/batch/upsert`, effect: write
- Permission keys: `tickets.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
