# Airtable access policy

An access policy limits which endpoints Airtable connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/airtable#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Airtable: its 33 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create airtable --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v0/meta/bases"},
    {"method": "GET", "path": "v0/meta/bases/{id}"},
    {"method": "GET", "path": "v0/meta/bases/{id}/blockInstallations"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/auditLogEvents"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/auditLogs"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/auditLogs/{id}"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/changeEvents"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/exports"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/exports/{id}"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/packages"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/personalAccessTokens"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/users"},
    {"method": "GET", "path": "v0/meta/enterpriseAccounts/{id}/users/{id}"},
    {"method": "GET", "path": "v0/meta/groups/{id}"},
    {"method": "POST", "path": "v0/{id}/{id}/getRecords"},
    {"method": "GET", "path": "v0/meta/bases/{id}/interfaces/{id}"},
    {"method": "GET", "path": "v0/meta/bases/{id}/portalCollaborators"},
    {"method": "GET", "path": "v0/{id}/{id}"},
    {"method": "POST", "path": "v0/{id}/{id}/listRecords"},
    {"method": "GET", "path": "v0/{id}/{id}/{id}"},
    {"method": "GET", "path": "v0/{id}/{id}/{id}/comments"},
    {"method": "GET", "path": "scim/v2/Groups"},
    {"method": "GET", "path": "scim/v2/Groups/{id}"},
    {"method": "GET", "path": "scim/v2/Users"},
    {"method": "GET", "path": "scim/v2/Users/{id}"},
    {"method": "GET", "path": "v0/meta/bases/{id}/shares"},
    {"method": "GET", "path": "v0/meta/bases/{id}/tables"},
    {"method": "GET", "path": "v0/meta/whoami"},
    {"method": "GET", "path": "v0/meta/bases/{id}/views"},
    {"method": "GET", "path": "v0/meta/bases/{id}/views/{id}"},
    {"method": "GET", "path": "v0/bases/{id}/webhooks"},
    {"method": "GET", "path": "v0/meta/workspaces/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/airtable#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
