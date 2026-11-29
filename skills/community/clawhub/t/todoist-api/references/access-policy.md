# Todoist access policy

An access policy limits which endpoints Todoist connections may call through Maton. Todoist doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/todoist#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Todoist: its 47 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create todoist --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/v1/tasks"},
    {"method": "GET", "path": "api/v1/tasks/completed/by_completion_date"},
    {"method": "GET", "path": "api/v1/tasks/completed/by_due_date"},
    {"method": "GET", "path": "api/v1/tasks/filter"},
    {"method": "GET", "path": "api/v1/tasks/{id}"},
    {"method": "GET", "path": "api/v1/projects"},
    {"method": "GET", "path": "api/v1/projects/archived"},
    {"method": "GET", "path": "api/v1/projects/permissions"},
    {"method": "GET", "path": "api/v1/projects/search"},
    {"method": "GET", "path": "api/v1/projects/{id}"},
    {"method": "GET", "path": "api/v1/projects/{id}/collaborators"},
    {"method": "GET", "path": "api/v1/projects/{id}/full"},
    {"method": "GET", "path": "api/v1/sections"},
    {"method": "GET", "path": "api/v1/sections/search"},
    {"method": "GET", "path": "api/v1/sections/{id}"},
    {"method": "GET", "path": "api/v1/labels"},
    {"method": "GET", "path": "api/v1/labels/search"},
    {"method": "GET", "path": "api/v1/labels/shared"},
    {"method": "GET", "path": "api/v1/labels/{id}"},
    {"method": "GET", "path": "api/v1/comments"},
    {"method": "GET", "path": "api/v1/comments/{id}"},
    {"method": "GET", "path": "api/v1/reminders"},
    {"method": "GET", "path": "api/v1/reminders/{id}"},
    {"method": "GET", "path": "api/v1/location_reminders"},
    {"method": "GET", "path": "api/v1/location_reminders/{id}"},
    {"method": "GET", "path": "api/v1/folders"},
    {"method": "GET", "path": "api/v1/folders/{id}"},
    {"method": "GET", "path": "api/v1/workspaces/invitations"},
    {"method": "GET", "path": "api/v1/workspaces/invitations/all"},
    {"method": "GET", "path": "api/v1/workspaces/joinable"},
    {"method": "GET", "path": "api/v1/workspaces/plan_details"},
    {"method": "GET", "path": "api/v1/workspaces/users"},
    {"method": "GET", "path": "api/v1/workspaces/{id}/projects/active"},
    {"method": "GET", "path": "api/v1/workspaces/{id}/projects/archived"},
    {"method": "GET", "path": "api/v1/tasks/completed/stats"},
    {"method": "GET", "path": "api/v1/activities"},
    {"method": "GET", "path": "api/v1/templates"},
    {"method": "GET", "path": "api/v1/templates/categories"},
    {"method": "GET", "path": "api/v1/templates/file"},
    {"method": "GET", "path": "api/v1/templates/preview"},
    {"method": "GET", "path": "api/v1/templates/{id}/preview"},
    {"method": "GET", "path": "api/v1/backups"},
    {"method": "GET", "path": "api/v1/id_mappings/{id}/{id}"},
    {"method": "POST", "path": "api/v1/payments/get_subscription_info"},
    {"method": "GET", "path": "api/v1/usage_billing/history"},
    {"method": "GET", "path": "api/v1/usage_billing/state"},
    {"method": "GET", "path": "api/v1/usage_billing/usage_summary"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/todoist#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
