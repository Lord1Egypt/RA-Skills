# Loops access policy

An access policy limits which endpoints Loops connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/loops#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Loops: its 38 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create loops --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/v1/api-key"},
    {"method": "GET", "path": "api/v1/audience-segments"},
    {"method": "GET", "path": "api/v1/audience-segments/{id}"},
    {"method": "GET", "path": "api/v1/campaign-groups"},
    {"method": "GET", "path": "api/v1/campaign-groups/{id}"},
    {"method": "GET", "path": "api/v1/campaigns"},
    {"method": "GET", "path": "api/v1/campaigns/{id}"},
    {"method": "GET", "path": "api/v1/campaigns/{id}/metrics"},
    {"method": "GET", "path": "api/v1/components"},
    {"method": "GET", "path": "api/v1/components/{id}"},
    {"method": "GET", "path": "api/v1/dedicated-sending-ips"},
    {"method": "GET", "path": "api/v1/contacts/properties"},
    {"method": "GET", "path": "api/v1/contacts/find"},
    {"method": "GET", "path": "api/v1/contacts/suppression"},
    {"method": "GET", "path": "api/v1/email-messages/{id}"},
    {"method": "GET", "path": "api/v1/email-messages/{id}/guardian"},
    {"method": "POST", "path": "api/v1/email-messages/{id}/render"},
    {"method": "GET", "path": "api/v1/event-patterns"},
    {"method": "GET", "path": "api/v1/event-patterns/by-name/{id}"},
    {"method": "GET", "path": "api/v1/event-patterns/{id}"},
    {"method": "GET", "path": "api/v1/footers"},
    {"method": "GET", "path": "api/v1/footers/{id}"},
    {"method": "GET", "path": "api/v1/footers/{id}/variants/{id}"},
    {"method": "GET", "path": "api/v1/lists"},
    {"method": "GET", "path": "api/v1/themes"},
    {"method": "GET", "path": "api/v1/themes/{id}"},
    {"method": "GET", "path": "api/v1/transactional"},
    {"method": "GET", "path": "api/v1/transactional-emails"},
    {"method": "GET", "path": "api/v1/transactional-emails/{id}"},
    {"method": "GET", "path": "api/v1/transactional-emails/{id}/metrics"},
    {"method": "GET", "path": "api/v1/transactional-groups"},
    {"method": "GET", "path": "api/v1/transactional-groups/{id}"},
    {"method": "GET", "path": "api/v1/workflow-groups"},
    {"method": "GET", "path": "api/v1/workflow-groups/{id}"},
    {"method": "GET", "path": "api/v1/workflows/{id}/nodes/{id}"},
    {"method": "GET", "path": "api/v1/workflows/{id}/nodes/{id}/metrics"},
    {"method": "GET", "path": "api/v1/workflows"},
    {"method": "GET", "path": "api/v1/workflows/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/loops#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
