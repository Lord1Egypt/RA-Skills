<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Batch, part 2

## Contents

- `deals-batch-create`
- `deals-batch-read`
- `deals-batch-update`
- `deals-batch-upsert`
- `emails-batch-archive`
- `emails-batch-create`
- `emails-batch-read`
- `emails-batch-update`
- `emails-batch-upsert`
- `leads-batch-archive`
- `leads-batch-create`
- `leads-batch-read`
- `leads-batch-update`
- `leads-batch-upsert`
- `meetings-batch-archive`
- `meetings-batch-create`
- `meetings-batch-read`
- `meetings-batch-update`
- `meetings-batch-upsert`
- `notes-batch-archive`
- `notes-batch-create`
- `notes-batch-read`
- `notes-batch-update`

## `hubspot api deals-batch-create [options]`

- What: Create a batch of deals
- Call: `POST /crm/objects/2026-03/0-3/batch/create`, effect: write
- Permission keys: `deals.create`, `crm.assign-others`, `deals.move`, `deals.close`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-batch-read [options]`

- What: Read a batch of deals by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/0-3/batch/read`, effect: read
- Permission keys: `deals.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-batch-update [options]`

- What: Update a batch of deals by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/0-3/batch/update`, effect: write
- Permission keys: `deals.update`, `crm.assign-others`, `deals.move`, `deals.close`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-batch-upsert [options]`

- What: Create or update a batch of deals by unique property values
- Call: `POST /crm/objects/2026-03/0-3/batch/upsert`, effect: write
- Permission keys: `deals.create`, `deals.update`, `crm.assign-others`, `deals.move`, `deals.close`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-batch-archive [options]`

- What: Archive a batch of emails by ID
- Call: `POST /crm/objects/2026-03/emails/batch/archive`, effect: destructive
- Permission keys: `emails.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-batch-create [options]`

- What: Create a batch of emails
- Call: `POST /crm/objects/2026-03/emails/batch/create`, effect: write
- Permission keys: `emails.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-batch-read [options]`

- What: Read a batch of emails by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/emails/batch/read`, effect: read
- Permission keys: `activities.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-batch-update [options]`

- What: Update a batch of emails by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/emails/batch/update`, effect: write
- Permission keys: `emails.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api emails-batch-upsert [options]`

- What: Create or update a batch of emails by unique property values
- Call: `POST /crm/objects/2026-03/emails/batch/upsert`, effect: write
- Permission keys: `emails.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-batch-archive [options]`

- What: Archive a batch of leads by ID
- Call: `POST /crm/objects/2026-03/leads/batch/archive`, effect: destructive
- Permission keys: `leads.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-batch-create [options]`

- What: Create a batch of leads
- Call: `POST /crm/objects/2026-03/leads/batch/create`, effect: write
- Permission keys: `leads.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-batch-read [options]`

- What: Read a batch of leads by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/leads/batch/read`, effect: read
- Permission keys: `leads.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-batch-update [options]`

- What: Update a batch of leads by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/leads/batch/update`, effect: write
- Permission keys: `leads.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api leads-batch-upsert [options]`

- What: Create or update a batch of leads by unique property values
- Call: `POST /crm/objects/2026-03/leads/batch/upsert`, effect: write
- Permission keys: `leads.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-batch-archive [options]`

- What: Archive a batch of meetings by ID
- Call: `POST /crm/objects/2026-03/meetings/batch/archive`, effect: destructive
- Permission keys: `meetings.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-batch-create [options]`

- What: Create a batch of meetings
- Call: `POST /crm/objects/2026-03/meetings/batch/create`, effect: write
- Permission keys: `meetings.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-batch-read [options]`

- What: Read a batch of meetings by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/meetings/batch/read`, effect: read
- Permission keys: `activities.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-batch-update [options]`

- What: Update a batch of meetings by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/meetings/batch/update`, effect: write
- Permission keys: `meetings.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api meetings-batch-upsert [options]`

- What: Create or update a batch of meetings by unique property values
- Call: `POST /crm/objects/2026-03/meetings/batch/upsert`, effect: write
- Permission keys: `meetings.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-batch-archive [options]`

- What: Archive a batch of notes by ID
- Call: `POST /crm/objects/2026-03/notes/batch/archive`, effect: destructive
- Permission keys: `notes.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-batch-create [options]`

- What: Create a batch of notes
- Call: `POST /crm/objects/2026-03/notes/batch/create`, effect: write
- Permission keys: `notes.write`, `activities.create`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-batch-read [options]`

- What: Read a batch of notes by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/notes/batch/read`, effect: read
- Permission keys: `activities.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api notes-batch-update [options]`

- What: Update a batch of notes by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/notes/batch/update`, effect: write
- Permission keys: `notes.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
