<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Basic, part 4

## Contents

- `owners-list`
- `pipelines-audit-list`
- `pipelines-create`
- `pipelines-delete`
- `pipelines-get`
- `pipelines-list`
- `pipelines-replace`
- `pipelines-stages-audit-list`
- `pipelines-stages-create`
- `pipelines-stages-delete`
- `pipelines-stages-get`
- `pipelines-stages-list`
- `pipelines-stages-replace`
- `pipelines-stages-update`
- `pipelines-update`
- `properties-create`
- `properties-delete`
- `properties-get`
- `properties-groups-create`
- `properties-groups-delete`
- `properties-groups-get`
- `properties-groups-list`

## `hubspot api owners-list [options]`

- What: List owners
- Call: `GET /crm/owners/2026-03`, effect: read
- Permission keys: `users.list`
- Pages: cursor: send `after` (query), read the next one from `paging.next.after`; items in `results`; page size in `limit` (query)

| Flag | Required | What |
|---|---|---|
| `--after <value>` | no | The paging cursor token of the last successfully read resource will be returned as the \`paging.next.after\` JSON property of a paged response containing more results. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--email <value>` | no | Filter by email address (optional) |
| `--limit <value>` | no | The maximum number of results to display per page. |
| `--all` | no | read every page, as the API pages it |

## `hubspot api pipelines-audit-list [options]`

- What: Return an audit of all changes to the pipeline
- Call: `GET /crm/pipelines/2026-03/{objectType}/{pipelineId}/audit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |

## `hubspot api pipelines-create [options]`

- What: Create a pipeline
- Call: `POST /crm/pipelines/2026-03/{objectType}`, effect: write
- Permission keys: `pipelines.write`
- Body: `PipelineInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api pipelines-delete [options]`

- What: Delete a pipeline
- Call: `DELETE /crm/pipelines/2026-03/{objectType}/{pipelineId}`, effect: destructive
- Permission keys: `pipelines.delete`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--validate-deal-stage-usages-before-delete <value>` | no | validateDealStageUsagesBeforeDelete |
| `--validate-references-before-delete <value>` | no | validateReferencesBeforeDelete |

## `hubspot api pipelines-get [options]`

- What: Return a pipeline by ID
- Call: `GET /crm/pipelines/2026-03/{objectType}/{pipelineId}`, effect: read
- Permission keys: `pipelines.show`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |

## `hubspot api pipelines-list [options]`

- What: Retrieve all pipelines
- Call: `GET /crm/pipelines/2026-03/{objectType}`, effect: read
- Permission keys: `pipelines.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |

## `hubspot api pipelines-replace [options]`

- What: Replace a pipeline
- Call: `PUT /crm/pipelines/2026-03/{objectType}/{pipelineId}`, effect: destructive
- Permission keys: `pipelines.delete`
- Body: `PipelineReplaceInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--validate-deal-stage-usages-before-delete <value>` | no | validateDealStageUsagesBeforeDelete |
| `--validate-references-before-delete <value>` | no | validateReferencesBeforeDelete |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api pipelines-stages-audit-list [options]`

- What: Retrieve a reverse chronological list of all changes made to a specific pipeline stage.
- Call: `GET /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages/{stageId}/audit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--stage-id <value>` | yes | stageId |

## `hubspot api pipelines-stages-create [options]`

- What: Create a pipeline stage
- Call: `POST /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages`, effect: write
- Permission keys: `pipelines.write`
- Body: `PipelineStageInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api pipelines-stages-delete [options]`

- What: Delete a pipeline stage
- Call: `DELETE /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages/{stageId}`, effect: destructive
- Permission keys: `pipelines.delete`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--stage-id <value>` | yes | stageId |
| `--validate-references-before-delete <value>` | no | validateReferencesBeforeDelete |

## `hubspot api pipelines-stages-get [options]`

- What: Return a pipeline stage by ID
- Call: `GET /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages/{stageId}`, effect: read
- Permission keys: `stages.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--stage-id <value>` | yes | stageId |

## `hubspot api pipelines-stages-list [options]`

- What: Return all stages of a pipeline
- Call: `GET /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages`, effect: read
- Permission keys: `stages.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |

## `hubspot api pipelines-stages-replace [options]`

- What: Replace a pipeline stage
- Call: `PUT /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages/{stageId}`, effect: write
- Permission keys: `pipelines.write`
- Body: `PipelineStageReplaceInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--stage-id <value>` | yes | stageId |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api pipelines-stages-update [options]`

- What: Update specific properties of an existing pipeline stage.
- Call: `PATCH /crm/pipelines/2026-03/{objectType}/{pipelineId}/stages/{stageId}`, effect: write
- Permission keys: `pipelines.write`
- Body: `PipelineStagePatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--stage-id <value>` | yes | stageId |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api pipelines-update [options]`

- What: Perform a partial update of the pipeline identified by pipelineId.
- Call: `PATCH /crm/pipelines/2026-03/{objectType}/{pipelineId}`, effect: write
- Permission keys: `pipelines.write`
- Body: `PipelinePatchInput`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | objectType |
| `--pipeline-id <value>` | yes | pipelineId |
| `--validate-deal-stage-usages-before-delete <value>` | no | validateDealStageUsagesBeforeDelete |
| `--validate-references-before-delete <value>` | no | validateReferencesBeforeDelete |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-create [options]`

- What: Create a property
- Call: `POST /crm/properties/2026-03/{objectType}`, effect: write
- Permission keys: `fields.write`
- Body: `PropertyCreate`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of object for which the property is being created, such as contacts, companies, or deals. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-delete [options]`

- What: Archive a property
- Call: `DELETE /crm/properties/2026-03/{objectType}/{propertyName}`, effect: destructive
- Permission keys: `fields.delete`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of CRM object that the property belongs to, such as contacts, companies, or deals. |
| `--property-name <value>` | yes | The unique name of the property to delete. |

## `hubspot api properties-get [options]`

- What: Read a property
- Call: `GET /crm/properties/2026-03/{objectType}/{propertyName}`, effect: read
- Permission keys: `fields.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of object the property belongs to, such as 'contacts' or 'deals'. |
| `--property-name <value>` | yes | The name of the property to retrieve. |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--data-sensitivity <value>` | no | The level of data sensitivity to filter properties by. Valid values are 'non\_sensitive', 'sensitive', and 'highly\_sensitive'. Defaults to 'non\_sensitive'. |
| `--locale <value>` | no | The locale to use for property labels and descriptions. |
| `--properties <value>` | no | A comma-separated list of property names to include in the response. |

## `hubspot api properties-groups-create [options]`

- What: Create a property group
- Call: `POST /crm/properties/2026-03/{objectType}/groups`, effect: write
- Permission keys: `fields.write`
- Body: `PropertyGroupCreate`, required

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of object for which the property group is being created, such as contacts, companies, or deals. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api properties-groups-delete [options]`

- What: Archive a property group
- Call: `DELETE /crm/properties/2026-03/{objectType}/groups/{groupName}`, effect: destructive
- Permission keys: `fields.delete`

| Flag | Required | What |
|---|---|---|
| `--group-name <value>` | yes | The unique name of the property group to be deleted. |
| `--object-type <value>` | yes | The type of object for which the property group is defined, such as contacts, companies, or deals. |

## `hubspot api properties-groups-get [options]`

- What: Read a property group
- Call: `GET /crm/properties/2026-03/{objectType}/groups/{groupName}`, effect: read
- Permission keys: `fields.list`

| Flag | Required | What |
|---|---|---|
| `--group-name <value>` | yes | The name of the property group to retrieve details for. |
| `--object-type <value>` | yes | The type of CRM object for which the property group is being retrieved, such as contacts or deals. |
| `--locale <value>` | no | The language locale to use for the response. This can affect the language of the labels and descriptions returned. |

## `hubspot api properties-groups-list [options]`

- What: Read all property groups
- Call: `GET /crm/properties/2026-03/{objectType}/groups`, effect: read
- Permission keys: `fields.list`

| Flag | Required | What |
|---|---|---|
| `--object-type <value>` | yes | The type of CRM object for which to retrieve property groups, such as 'contacts' or 'deals'. |
| `--locale <value>` | no | The language locale to use for property group labels. This can help in displaying labels in the preferred language. |
