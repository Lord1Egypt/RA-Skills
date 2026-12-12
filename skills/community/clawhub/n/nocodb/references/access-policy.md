# NocoDB access policy

An access policy limits which endpoints NocoDB connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/nocodb#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for NocoDB: its 32 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create nocodb --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/v1/auth/user/me"},
    {"method": "GET", "path": "api/v2/tables/{id}/links/{id}/records/{id}"},
    {"method": "GET", "path": "api/v2/tables/{id}/records"},
    {"method": "GET", "path": "api/v2/tables/{id}/records/count"},
    {"method": "GET", "path": "api/v2/tables/{id}/records/{id}"},
    {"method": "GET", "path": "api/v3/data/{id}/{id}/count"},
    {"method": "GET", "path": "api/v3/data/{id}/{id}/links/{id}/{id}"},
    {"method": "GET", "path": "api/v3/data/{id}/{id}/records"},
    {"method": "GET", "path": "api/v3/data/{id}/{id}/records/{id}"},
    {"method": "GET", "path": "api/v3/docs/{id}"},
    {"method": "GET", "path": "api/v3/docs/{id}/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards/{id}/data"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards/{id}/widgets"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards/{id}/widgets/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/dashboards/{id}/widgets/{id}/data"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/fields/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/permissions"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/tables"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/tables/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/tables/{id}/records/{id}/comments"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/tables/{id}/views"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/views/{id}"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/views/{id}/filters"},
    {"method": "GET", "path": "api/v3/meta/bases/{id}/views/{id}/sorts"},
    {"method": "GET", "path": "api/v3/meta/workspaces"},
    {"method": "GET", "path": "api/v3/meta/workspaces/{id}"},
    {"method": "GET", "path": "api/v3/meta/workspaces/{id}/bases"},
    {"method": "GET", "path": "api/v3/meta/workspaces/{id}/teams"},
    {"method": "GET", "path": "api/v3/meta/workspaces/{id}/teams/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/nocodb#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
