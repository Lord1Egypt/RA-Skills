<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# HubSpot API: Basic, part 1

## Contents

- `account-info-api-usage-daily-private-apps-list`
- `account-info-details-list`
- `associations-delete`
- `associations-get`
- `associations-replace`
- `associations-usage-high-usage-report-update`
- `calls-create`
- `calls-delete`
- `calls-get`
- `calls-list`
- `calls-update`
- `companies-create`
- `companies-delete`
- `companies-get`
- `companies-list`
- `companies-update`
- `contacts-create`
- `contacts-delete`

## `hubspot api account-info-api-usage-daily-private-apps-list`

- What: Retrieve private app daily API usage
- Call: `GET /account-info/2026-03/api-usage/daily/private-apps`, effect: read

## `hubspot api account-info-details-list`

- What: Retrieve account details
- Call: `GET /account-info/2026-03/details`, effect: read

## `hubspot api associations-delete [options]`

- What: delete-/crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}_/crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}
- Call: `DELETE /crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}`, effect: destructive
- Permission keys: `associations.delete`

| Flag | Required | What |
|---|---|---|
| `--object-id <value>` | yes | objectId |
| `--object-type <value>` | yes | objectType |
| `--to-object-id <value>` | yes | toObjectId |
| `--to-object-type <value>` | yes | toObjectType |

## `hubspot api associations-get [options]`

- What: Retrieve all associations by object type
- Call: `GET /crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}`, effect: read
- Pages: cursor: send `after` (query), read the next one from `paging.next.after`; items in `results`; page size in `limit` (query)

| Flag | Required | What |
|---|---|---|
| `--object-id <value>` | yes | objectId |
| `--object-type <value>` | yes | objectType |
| `--to-object-type <value>` | yes | toObjectType |
| `--after <value>` | no | The paging cursor token of the last successfully read resource will be returned as the \`paging.next.after\` JSON property of a paged response containing more results. |
| `--limit <value>` | no | The maximum number of results to display per page. |
| `--all` | no | read every page, as the API pages it |

## `hubspot api associations-replace [options]`

- What: put-/crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}_/crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}
- Call: `PUT /crm/objects/2026-03/{objectType}/{objectId}/associations/{toObjectType}/{toObjectId}`, effect: write
- Permission keys: `associations.write`
- Body: `PutCrmObjects202603ObjectTypeObjectIdAssociationsToObjectTypeToObjectIdCrmObjects202603ObjectTypeObjectIdAssociationsToObjectTypeToObjectIdRequest`, required

| Flag | Required | What |
|---|---|---|
| `--object-id <value>` | yes | objectId |
| `--object-type <value>` | yes | objectType |
| `--to-object-id <value>` | yes | toObjectId |
| `--to-object-type <value>` | yes | toObjectType |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api associations-usage-high-usage-report-update [options]`

- What: Report high usage
- Call: `POST /crm/associations/2026-03/usage/high-usage-report/{userId}`, effect: write
- Permission keys: `associations.write`

| Flag | Required | What |
|---|---|---|
| `--user-id <value>` | yes | userId |

## `hubspot api calls-create [options]`

- What: Create
- Call: `POST /crm/objects/2026-03/calls`, effect: write
- Permission keys: `calls.write`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api calls-delete [options]`

- What: Archive
- Call: `DELETE /crm/objects/2026-03/calls/{callId}`, effect: destructive
- Permission keys: `calls.delete`

| Flag | Required | What |
|---|---|---|
| `--call-id <value>` | yes | callId |

## `hubspot api calls-get [options]`

- What: Read
- Call: `GET /crm/objects/2026-03/calls/{callId}`, effect: read
- Permission keys: `activities.list`

| Flag | Required | What |
|---|---|---|
| `--call-id <value>` | yes | callId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api calls-list [options]`

- What: List
- Call: `GET /crm/objects/2026-03/calls`, effect: read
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

## `hubspot api calls-update [options]`

- What: Update
- Call: `PATCH /crm/objects/2026-03/calls/{callId}`, effect: write
- Permission keys: `calls.write`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--call-id <value>` | yes | callId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-create [options]`

- What: Create a company
- Call: `POST /crm/objects/2026-03/companies`, effect: write
- Permission keys: `organizations.create`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api companies-delete [options]`

- What: Archive a company
- Call: `DELETE /crm/objects/2026-03/companies/{companyId}`, effect: destructive
- Permission keys: `organizations.delete`

| Flag | Required | What |
|---|---|---|
| `--company-id <value>` | yes | companyId |

## `hubspot api companies-get [options]`

- What: Retrieve a company
- Call: `GET /crm/objects/2026-03/companies/{companyId}`, effect: read
- Permission keys: `organizations.show`

| Flag | Required | What |
|---|---|---|
| `--company-id <value>` | yes | companyId |
| `--archived <value>` | no | Whether to return only results that have been archived. |
| `--associations <value>` | no | A comma separated list of object types to retrieve associated IDs for. If any of the specified associations do not exist, they will be ignored. |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--properties <value>` | no | A comma separated list of the properties to be returned in the response. If any of the specified properties are not present on the requested object(s), they will be ignored. |
| `--properties-with-history <value>` | no | A comma separated list of the properties to be returned along with their history of previous values. If any of the specified properties are not present on the requested object(s), they will be ignored. |

## `hubspot api companies-list [options]`

- What: Retrieve companies
- Call: `GET /crm/objects/2026-03/companies`, effect: read
- Permission keys: `organizations.list`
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

## `hubspot api companies-update [options]`

- What: Update a company
- Call: `PATCH /crm/objects/2026-03/companies/{companyId}`, effect: write
- Permission keys: `organizations.update`, `crm.assign-others`
- Body: `SimplePublicObjectInput`, required

| Flag | Required | What |
|---|---|---|
| `--company-id <value>` | yes | companyId |
| `--id-property <value>` | no | The name of a property whose values are unique for this object type |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-create [options]`

- What: Create a contact
- Call: `POST /crm/objects/2026-03/contacts`, effect: write
- Permission keys: `people.create`, `crm.assign-others`
- Body: `SimplePublicObjectInputForCreate`, required

| Flag | Required | What |
|---|---|---|
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `hubspot api contacts-delete [options]`

- What: Archive a contact
- Call: `DELETE /crm/objects/2026-03/contacts/{contactId}`, effect: destructive
- Permission keys: `people.delete`

| Flag | Required | What |
|---|---|---|
| `--contact-id <value>` | yes | contactId |
