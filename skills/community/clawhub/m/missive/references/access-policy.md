# Missive access policy

An access policy limits which endpoints Missive connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/missive#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Missive: its 22 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create missive --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v1/analytics/reports/{id}"},
    {"method": "POST", "path": "v1/analytics/reports"},
    {"method": "GET", "path": "v1/contact_books"},
    {"method": "GET", "path": "v1/contact_groups"},
    {"method": "GET", "path": "v1/contacts"},
    {"method": "GET", "path": "v1/contacts/{id}"},
    {"method": "GET", "path": "v1/conversations"},
    {"method": "GET", "path": "v1/conversations/{id}"},
    {"method": "GET", "path": "v1/conversations/{id}/comments"},
    {"method": "GET", "path": "v1/conversations/{id}/drafts"},
    {"method": "GET", "path": "v1/conversations/{id}/messages"},
    {"method": "GET", "path": "v1/conversations/{id}/posts"},
    {"method": "GET", "path": "v1/messages"},
    {"method": "GET", "path": "v1/messages/{id}"},
    {"method": "GET", "path": "v1/organizations"},
    {"method": "GET", "path": "v1/responses"},
    {"method": "GET", "path": "v1/responses/{id}"},
    {"method": "GET", "path": "v1/shared_labels"},
    {"method": "GET", "path": "v1/tasks"},
    {"method": "GET", "path": "v1/tasks/{id}"},
    {"method": "GET", "path": "v1/teams"},
    {"method": "GET", "path": "v1/users"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/missive#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
