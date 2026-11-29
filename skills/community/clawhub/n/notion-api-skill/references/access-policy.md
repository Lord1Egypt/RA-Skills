# Notion access policy

An access policy limits which endpoints Notion connections may call through Maton. Notion doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/notion#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Notion: its 34 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create notion --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v1/ai/plugins"},
    {"method": "GET", "path": "v1/ai/plugins/{id}"},
    {"method": "GET", "path": "v1/ai/skills/{id}"},
    {"method": "POST", "path": "v1/agents/query"},
    {"method": "GET", "path": "v1/agents/{id}"},
    {"method": "GET", "path": "v1/agents/{id}/insights"},
    {"method": "GET", "path": "v1/blocks/{id}"},
    {"method": "GET", "path": "v1/blocks/{id}/children"},
    {"method": "GET", "path": "v1/comments"},
    {"method": "GET", "path": "v1/comments/{id}"},
    {"method": "GET", "path": "v1/custom_emojis"},
    {"method": "GET", "path": "v1/data_sources/{id}"},
    {"method": "POST", "path": "v1/data_sources/{id}/query"},
    {"method": "GET", "path": "v1/data_sources/{id}/templates"},
    {"method": "GET", "path": "v1/databases"},
    {"method": "GET", "path": "v1/databases/{id}"},
    {"method": "POST", "path": "v1/databases/{id}/query"},
    {"method": "GET", "path": "v1/file_uploads"},
    {"method": "GET", "path": "v1/file_uploads/{id}"},
    {"method": "POST", "path": "v1/blocks/meeting_notes/query"},
    {"method": "GET", "path": "v1/pages/{id}"},
    {"method": "GET", "path": "v1/pages/{id}/markdown"},
    {"method": "GET", "path": "v1/pages/{id}/properties/{id}"},
    {"method": "POST", "path": "v1/search"},
    {"method": "POST", "path": "v1/sessions/query"},
    {"method": "GET", "path": "v1/sessions/{id}"},
    {"method": "POST", "path": "v1/sessions/{id}/events/query"},
    {"method": "GET", "path": "v1/users"},
    {"method": "GET", "path": "v1/users/me"},
    {"method": "GET", "path": "v1/users/{id}"},
    {"method": "GET", "path": "v1/views"},
    {"method": "GET", "path": "v1/views/{id}"},
    {"method": "POST", "path": "v1/views/{id}/queries"},
    {"method": "GET", "path": "v1/views/{id}/queries/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/notion#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
