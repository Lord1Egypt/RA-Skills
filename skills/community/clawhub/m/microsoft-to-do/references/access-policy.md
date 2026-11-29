# Microsoft To Do access policy

An access policy limits which endpoints Microsoft To Do connections may call through Maton. Microsoft To Do doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/microsoft-to-do#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Microsoft To Do: its 44 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create microsoft-to-do --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v1.0/me/todo/lists/**"},
    {"method": "GET", "path": "v1.0/me/todo"},
    {"method": "GET", "path": "v1.0/me/todo/lists"},
    {"method": "GET", "path": "v1.0/me/todo/lists/delta"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/extensions"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/extensions/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/**"},
    {"method": "GET", "path": "v1.0/users/{id}/todo"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/delta"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/extensions"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/extensions/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/delta"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/extensions"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/extensions/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/delta"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/extensions"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/extensions/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/checklistItems"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/checklistItems/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/checklistItems"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/checklistItems/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/linkedResources"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/linkedResources/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/linkedResources"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/linkedResources/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/attachments"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/attachments/{id}"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/attachments/{id}/$value"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/attachmentSessions"},
    {"method": "GET", "path": "v1.0/me/todo/lists/{id}/tasks/{id}/attachmentSessions/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/attachments"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/attachments/{id}"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/attachments/{id}/$value"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/attachmentSessions"},
    {"method": "GET", "path": "v1.0/users/{id}/todo/lists/{id}/tasks/{id}/attachmentSessions/{id}"},
    {"method": "GET", "path": "v1.0/subscriptions"},
    {"method": "GET", "path": "v1.0/subscriptions/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/microsoft-to-do#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
