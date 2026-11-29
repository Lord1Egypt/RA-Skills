# ClickUp access policy

An access policy limits which endpoints ClickUp connections may call through Maton. ClickUp doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/clickup#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for ClickUp: its 50 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create clickup --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/v2/user"},
    {"method": "GET", "path": "api/v2/comment/{id}/reply"},
    {"method": "GET", "path": "api/v2/list/{id}/comment"},
    {"method": "GET", "path": "api/v2/task/{id}/comment"},
    {"method": "GET", "path": "api/v2/view/{id}/comment"},
    {"method": "GET", "path": "api/v2/folder/{id}/field"},
    {"method": "GET", "path": "api/v2/list/{id}/field"},
    {"method": "GET", "path": "api/v2/space/{id}/field"},
    {"method": "GET", "path": "api/v2/team/{id}/field"},
    {"method": "GET", "path": "api/v2/team/{id}/custom_item"},
    {"method": "GET", "path": "api/v2/folder/{id}"},
    {"method": "GET", "path": "api/v2/space/{id}/folder"},
    {"method": "GET", "path": "api/v2/goal/{id}"},
    {"method": "GET", "path": "api/v2/team/{id}/goal"},
    {"method": "GET", "path": "api/v2/team/{id}/guest/{id}"},
    {"method": "GET", "path": "api/v2/folder/{id}/list"},
    {"method": "GET", "path": "api/v2/list/{id}"},
    {"method": "GET", "path": "api/v2/space/{id}/list"},
    {"method": "GET", "path": "api/v2/list/{id}/member"},
    {"method": "GET", "path": "api/v2/task/{id}/member"},
    {"method": "GET", "path": "api/v2/team/{id}/customroles"},
    {"method": "GET", "path": "api/v2/team/{id}/shared"},
    {"method": "GET", "path": "api/v2/space/{id}"},
    {"method": "GET", "path": "api/v2/team/{id}/space"},
    {"method": "GET", "path": "api/v2/space/{id}/tag"},
    {"method": "GET", "path": "api/v2/list/{id}/task"},
    {"method": "GET", "path": "api/v2/task/bulk_time_in_status/task_ids"},
    {"method": "GET", "path": "api/v2/task/{id}"},
    {"method": "GET", "path": "api/v2/task/{id}/time_in_status"},
    {"method": "GET", "path": "api/v2/team/{id}/task"},
    {"method": "GET", "path": "api/v2/team/{id}/folder_template"},
    {"method": "GET", "path": "api/v2/team/{id}/list_template"},
    {"method": "GET", "path": "api/v2/team/{id}/taskTemplate"},
    {"method": "GET", "path": "api/v2/team/{id}/time_entries"},
    {"method": "GET", "path": "api/v2/team/{id}/time_entries/current"},
    {"method": "GET", "path": "api/v2/team/{id}/time_entries/tags"},
    {"method": "GET", "path": "api/v2/team/{id}/time_entries/{id}"},
    {"method": "GET", "path": "api/v2/team/{id}/time_entries/{id}/history"},
    {"method": "GET", "path": "api/v2/task/{id}/time"},
    {"method": "GET", "path": "api/v2/group"},
    {"method": "GET", "path": "api/v2/team/{id}/user/{id}"},
    {"method": "GET", "path": "api/v2/folder/{id}/view"},
    {"method": "GET", "path": "api/v2/list/{id}/view"},
    {"method": "GET", "path": "api/v2/space/{id}/view"},
    {"method": "GET", "path": "api/v2/team/{id}/view"},
    {"method": "GET", "path": "api/v2/view/{id}"},
    {"method": "GET", "path": "api/v2/view/{id}/task"},
    {"method": "GET", "path": "api/v2/team"},
    {"method": "GET", "path": "api/v2/team/{id}/plan"},
    {"method": "GET", "path": "api/v2/team/{id}/seats"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/clickup#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
