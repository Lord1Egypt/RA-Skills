<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Batch, part 1

## Contents

- `associations-batch-archive`
- `associations-batch-associate-default`
- `associations-batch-create`
- `associations-batch-labels-archive`
- `associations-batch-read`
- `associations-default-replace`
- `calls-batch-archive`
- `calls-batch-create`
- `calls-batch-read`
- `calls-batch-update`
- `calls-batch-upsert`
- `companies-batch-archive`
- `companies-batch-create`
- `companies-batch-read`
- `companies-batch-update`
- `companies-batch-upsert`
- `contacts-batch-archive`
- `contacts-batch-create`
- `contacts-batch-read`
- `contacts-batch-update`
- `contacts-batch-upsert`
- `deals-batch-archive`

## `hubspot api associations-batch-archive [options]`

- What: Remove associations
- Call: `POST /crm/associations/2026-03/{fromObjectType}/{toObjectType}/batch/archive`, effect: destructive
- Permission keys: `associations.delete`
- Body: `BatchInputPublicAssociationMultiArchive`, required

| Flag | Required | What |
|---|---|---|
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-batch-associate-default [options]`

- What: Create Default Associations
- Call: `POST /crm/associations/2026-03/{fromObjectType}/{toObjectType}/batch/associate/default`, effect: write
- Permission keys: `associations.write`
- Body: `BatchInputPublicDefaultAssociationMultiPost`, required

| Flag | Required | What |
|---|---|---|
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-batch-create [options]`

- What: Associate records (labelled)
- Call: `POST /crm/associations/2026-03/{fromObjectType}/{toObjectType}/batch/create`, effect: write
- Permission keys: `associations.write`
- Body: `BatchInputPublicAssociationMultiPost`, required

| Flag | Required | What |
|---|---|---|
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-batch-labels-archive [options]`

- What: Delete Specific Labels
- Call: `POST /crm/associations/2026-03/{fromObjectType}/{toObjectType}/batch/labels/archive`, effect: destructive
- Permission keys: `associations.delete`
- Body: `BatchInputPublicAssociationMultiPost`, required

| Flag | Required | What |
|---|---|---|
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-batch-read [options]`

- What: Retrieve associations
- Call: `POST /crm/associations/2026-03/{fromObjectType}/{toObjectType}/batch/read`, effect: read
- Body: `BatchInputPublicFetchAssociationsBatchRequest`, required

| Flag | Required | What |
|---|---|---|
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-default-replace [options]`

- What: put-/crm/objects/2026-03/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}_/crm/objects/2026-03/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}
- Call: `PUT /crm/objects/2026-03/{fromObjectType}/{fromObjectId}/associations/default/{toObjectType}/{toObjectId}`, effect: write
- Permission keys: `associations.write`

| Flag | Required | What |
|---|---|---|
| `--from-object-id <value>` | yes | fromObjectId |
| `--from-object-type <value>` | yes | fromObjectType |
| `--to-object-id <value>` | yes | toObjectId |
| `--to-object-type <value>` | yes | toObjectType |

## `hubspot api calls-batch-archive [options]`

- What: Archive a batch of calls by ID
- Call: `POST /crm/objects/2026-03/calls/batch/archive`, effect: destructive
- Permission keys: `calls.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api calls-batch-create [options]`

- What: Create a batch of calls
- Call: `POST /crm/objects/2026-03/calls/batch/create`, effect: write
- Permission keys: `calls.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api calls-batch-read [options]`

- What: Read a batch of calls by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/calls/batch/read`, effect: read
- Permission keys: `activities.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api calls-batch-update [options]`

- What: Update a batch of calls by internal ID, or unique property values
- Call: `POST /crm/objects/2026-03/calls/batch/update`, effect: write
- Permission keys: `calls.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api calls-batch-upsert [options]`

- What: Create or update a batch of calls by unique property values
- Call: `POST /crm/objects/2026-03/calls/batch/upsert`, effect: write
- Permission keys: `calls.write`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-batch-archive [options]`

- What: Archive a batch of companies
- Call: `POST /crm/objects/2026-03/companies/batch/archive`, effect: destructive
- Permission keys: `organizations.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-batch-create [options]`

- What: Create a batch of companies
- Call: `POST /crm/objects/2026-03/companies/batch/create`, effect: write
- Permission keys: `organizations.create`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-batch-read [options]`

- What: Retrieve a batch of companies
- Call: `POST /crm/objects/2026-03/companies/batch/read`, effect: read
- Permission keys: `organizations.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-batch-update [options]`

- What: Update a batch of companies
- Call: `POST /crm/objects/2026-03/companies/batch/update`, effect: write
- Permission keys: `organizations.update`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-batch-upsert [options]`

- What: Create or update a batch of companies by unique property values
- Call: `POST /crm/objects/2026-03/companies/batch/upsert`, effect: write
- Permission keys: `organizations.create`, `organizations.update`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-batch-archive [options]`

- What: Archive a batch of contacts
- Call: `POST /crm/objects/2026-03/contacts/batch/archive`, effect: destructive
- Permission keys: `people.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-batch-create [options]`

- What: Create a batch of contacts
- Call: `POST /crm/objects/2026-03/contacts/batch/create`, effect: write
- Permission keys: `people.create`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-batch-read [options]`

- What: Retrieve a batch of contacts
- Call: `POST /crm/objects/2026-03/contacts/batch/read`, effect: read
- Permission keys: `people.list`
- Body: `BatchReadInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-batch-update [options]`

- What: Update a batch of contacts
- Call: `POST /crm/objects/2026-03/contacts/batch/update`, effect: write
- Permission keys: `people.update`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-batch-upsert [options]`

- What: Create or update a batch of contacts
- Call: `POST /crm/objects/2026-03/contacts/batch/upsert`, effect: write
- Permission keys: `people.create`, `people.update`, `crm.assign-others`
- Body: `BatchInputSimplePublicObjectBatchInputUpsert`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api deals-batch-archive [options]`

- What: Archive a batch of deals by ID
- Call: `POST /crm/objects/2026-03/0-3/batch/archive`, effect: destructive
- Permission keys: `deals.delete`
- Body: `BatchInputSimplePublicObjectId`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
