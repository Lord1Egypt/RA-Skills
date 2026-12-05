# folk access policy

An access policy limits which endpoints folk connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/folk#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for folk: its 42 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create folk --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v1/campaigns"},
    {"method": "GET", "path": "v1/campaigns/{id}"},
    {"method": "GET", "path": "v1/campaigns/{id}/messages"},
    {"method": "GET", "path": "v1/campaigns/{id}/messages/{id}"},
    {"method": "GET", "path": "v1/campaigns/{id}/variables"},
    {"method": "GET", "path": "v1/message-senders"},
    {"method": "GET", "path": "v1/companies"},
    {"method": "POST", "path": "v1/companies/search"},
    {"method": "GET", "path": "v1/companies/{id}"},
    {"method": "GET", "path": "v1/credits"},
    {"method": "GET", "path": "v1/groups/{id}/{id}"},
    {"method": "POST", "path": "v1/groups/{id}/{id}/search"},
    {"method": "GET", "path": "v1/groups/{id}/{id}/{id}"},
    {"method": "GET", "path": "v1/dashboards"},
    {"method": "GET", "path": "v1/dashboards/{id}"},
    {"method": "GET", "path": "v1/dashboards/{id}/charts/{id}"},
    {"method": "GET", "path": "v1/groups/{id}/custom-fields/{id}"},
    {"method": "GET", "path": "v1/groups/{id}/custom-fields/{id}/{id}"},
    {"method": "GET", "path": "v1/groups/{id}/members"},
    {"method": "GET", "path": "v1/groups"},
    {"method": "GET", "path": "v1/interactions"},
    {"method": "GET", "path": "v1/interactions/past"},
    {"method": "GET", "path": "v1/interactions/upcoming"},
    {"method": "GET", "path": "v1/interactions/{id}"},
    {"method": "GET", "path": "v1/notes"},
    {"method": "GET", "path": "v1/notes/{id}"},
    {"method": "GET", "path": "v1/people"},
    {"method": "POST", "path": "v1/people/search"},
    {"method": "GET", "path": "v1/people/{id}"},
    {"method": "GET", "path": "v1/person-enrichments"},
    {"method": "GET", "path": "v1/person-enrichments/{id}"},
    {"method": "GET", "path": "v1/reminders"},
    {"method": "GET", "path": "v1/reminders/{id}"},
    {"method": "GET", "path": "v1/tasks"},
    {"method": "GET", "path": "v1/tasks/{id}"},
    {"method": "GET", "path": "v1/users"},
    {"method": "GET", "path": "v1/users/me"},
    {"method": "GET", "path": "v1/users/{id}"},
    {"method": "GET", "path": "v1/views"},
    {"method": "GET", "path": "v1/views/{id}"},
    {"method": "GET", "path": "v1/webhooks"},
    {"method": "GET", "path": "v1/webhooks/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/folk#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
