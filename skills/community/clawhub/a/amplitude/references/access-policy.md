# Amplitude access policy

An access policy limits which endpoints Amplitude connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/amplitude#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Amplitude: its 40 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create amplitude --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/2/composition"},
    {"method": "GET", "path": "api/2/deletions/users"},
    {"method": "GET", "path": "api/2/events/list"},
    {"method": "GET", "path": "api/2/events/segmentation"},
    {"method": "GET", "path": "api/2/export"},
    {"method": "GET", "path": "api/2/funnels"},
    {"method": "GET", "path": "api/2/lookup_table"},
    {"method": "GET", "path": "api/2/lookup_table/{id}"},
    {"method": "GET", "path": "api/2/realtime"},
    {"method": "GET", "path": "api/2/retention"},
    {"method": "GET", "path": "api/2/revenue/ltv"},
    {"method": "GET", "path": "api/2/sessions/average"},
    {"method": "GET", "path": "api/2/sessions/length"},
    {"method": "GET", "path": "api/2/sessions/peruser"},
    {"method": "GET", "path": "api/2/taxonomy/category"},
    {"method": "GET", "path": "api/2/taxonomy/category/{id}"},
    {"method": "GET", "path": "api/2/taxonomy/event"},
    {"method": "GET", "path": "api/2/taxonomy/event-property"},
    {"method": "GET", "path": "api/2/taxonomy/event-property/{id}"},
    {"method": "GET", "path": "api/2/taxonomy/event/{id}"},
    {"method": "GET", "path": "api/2/taxonomy/group-property"},
    {"method": "GET", "path": "api/2/taxonomy/group-property/{id}"},
    {"method": "GET", "path": "api/2/taxonomy/user-property"},
    {"method": "GET", "path": "api/2/taxonomy/user-property/{id}"},
    {"method": "GET", "path": "api/2/useractivity"},
    {"method": "GET", "path": "api/2/users"},
    {"method": "GET", "path": "api/2/usersearch"},
    {"method": "GET", "path": "api/3/annotation-categories"},
    {"method": "GET", "path": "api/3/annotation-categories/{id}"},
    {"method": "GET", "path": "api/3/annotations"},
    {"method": "GET", "path": "api/3/annotations/{id}"},
    {"method": "GET", "path": "api/3/chart/{id}/csv"},
    {"method": "GET", "path": "api/3/chart/{id}/query"},
    {"method": "GET", "path": "api/3/cohorts"},
    {"method": "GET", "path": "api/3/cohorts/usage"},
    {"method": "GET", "path": "api/3/lookup_table"},
    {"method": "GET", "path": "api/3/lookup_table/{id}"},
    {"method": "GET", "path": "api/3/lookup_table/{id}/csv"},
    {"method": "GET", "path": "api/5/cohorts/request-status/{id}"},
    {"method": "GET", "path": "api/5/cohorts/request/{id}/file"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/amplitude#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
