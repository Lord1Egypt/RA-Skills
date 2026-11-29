# Netlify access policy

An access policy limits which endpoints Netlify connections may call through Maton. Netlify doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/netlify#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Netlify: its 53 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create netlify --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/v1/accounts/types"},
    {"method": "GET", "path": "api/v1/services"},
    {"method": "GET", "path": "api/v1/services/{id}"},
    {"method": "GET", "path": "api/v1/services/{id}/manifest"},
    {"method": "GET", "path": "api/v1/agent_runners"},
    {"method": "GET", "path": "api/v1/agent_runners/{id}"},
    {"method": "GET", "path": "api/v1/agent_runners/{id}/diff"},
    {"method": "GET", "path": "api/v1/agent_runners/{id}/sessions"},
    {"method": "GET", "path": "api/v1/agent_runners/{id}/sessions/{id}"},
    {"method": "GET", "path": "api/v1/ai-gateway/providers"},
    {"method": "GET", "path": "api/v1/sites/{id}/assets"},
    {"method": "GET", "path": "api/v1/sites/{id}/assets/{id}"},
    {"method": "GET", "path": "api/v1/accounts/{id}/audit"},
    {"method": "GET", "path": "api/v1/billing/payment_methods"},
    {"method": "GET", "path": "api/v1/sites/{id}/plugin_runs/latest"},
    {"method": "GET", "path": "api/v1/builds/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/builds"},
    {"method": "GET", "path": "api/v1/{id}/builds/status"},
    {"method": "GET", "path": "api/v1/sites/{id}/database/compute/settings"},
    {"method": "GET", "path": "api/v1/sites/{id}/database/migrations"},
    {"method": "GET", "path": "api/v1/sites/{id}/database/migrations/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/database/snapshots"},
    {"method": "GET", "path": "api/v1/deploy_keys"},
    {"method": "GET", "path": "api/v1/deploy_keys/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/deployed-branches"},
    {"method": "GET", "path": "api/v1/sites/{id}/dev_servers"},
    {"method": "GET", "path": "api/v1/sites/{id}/dev_servers/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/dns"},
    {"method": "GET", "path": "api/v1/dns_zones"},
    {"method": "GET", "path": "api/v1/dns_zones/{id}"},
    {"method": "GET", "path": "api/v1/dns_zones/{id}/dns_records"},
    {"method": "GET", "path": "api/v1/dns_zones/{id}/dns_records/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/files"},
    {"method": "GET", "path": "api/v1/sites/{id}/files/**"},
    {"method": "GET", "path": "api/v1/forms/{id}/submissions"},
    {"method": "GET", "path": "api/v1/sites/{id}/forms"},
    {"method": "GET", "path": "api/v1/sites/{id}/functions"},
    {"method": "GET", "path": "api/v1/hooks/types"},
    {"method": "POST", "path": "api/v1/sites/{id}/identity/{id}/users/lookup"},
    {"method": "GET", "path": "api/v1/sites/{id}/identity/{id}/users/{id}"},
    {"method": "GET", "path": "api/v1/{id}/members"},
    {"method": "GET", "path": "api/v1/{id}/members/{id}"},
    {"method": "GET", "path": "api/v1/oauth/tickets/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/metadata"},
    {"method": "GET", "path": "api/v1/sites/{id}/snippets"},
    {"method": "GET", "path": "api/v1/sites/{id}/snippets/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/ssl"},
    {"method": "GET", "path": "api/v1/sites/{id}/ssl/certificates"},
    {"method": "GET", "path": "api/v1/sites/{id}/submissions"},
    {"method": "GET", "path": "api/v1/submissions/{id}"},
    {"method": "GET", "path": "api/v1/sites/{id}/traffic_splits"},
    {"method": "GET", "path": "api/v1/sites/{id}/traffic_splits/{id}"},
    {"method": "GET", "path": "api/v1/user"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/netlify#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
