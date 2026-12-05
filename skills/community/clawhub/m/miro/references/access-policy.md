# Miro access policy

An access policy limits which endpoints Miro connections may call through Maton. Miro doesn't offer a choice of OAuth scopes, so an access policy is the way to narrow a connection. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/miro#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Miro: its 74 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create miro --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "v1/oauth-token"},
    {"method": "GET", "path": "v2-experimental/apps/{id}/metrics"},
    {"method": "GET", "path": "v2-experimental/apps/{id}/metrics-total"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/code_widgets"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/code_widgets/{id}"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/items"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/items/{id}"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/mindmap_nodes"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/mindmap_nodes/{id}"},
    {"method": "GET", "path": "v2-experimental/boards/{id}/shapes/{id}"},
    {"method": "GET", "path": "v2/audit/logs"},
    {"method": "GET", "path": "v2/boards"},
    {"method": "GET", "path": "v2/boards/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/app_cards/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/cards/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/connectors"},
    {"method": "GET", "path": "v2/boards/{id}/connectors/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/docs/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/documents/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/embeds/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/frames/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/groups"},
    {"method": "GET", "path": "v2/boards/{id}/groups/items"},
    {"method": "GET", "path": "v2/boards/{id}/groups/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/images/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/items"},
    {"method": "GET", "path": "v2/boards/{id}/items/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/items/{id}/tags"},
    {"method": "GET", "path": "v2/boards/{id}/members"},
    {"method": "GET", "path": "v2/boards/{id}/members/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/shapes/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/sticky_notes/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/tags"},
    {"method": "GET", "path": "v2/boards/{id}/tags/{id}"},
    {"method": "GET", "path": "v2/boards/{id}/texts/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/ai-interaction-logs"},
    {"method": "GET", "path": "v2/orgs/{id}/boards/export/jobs"},
    {"method": "GET", "path": "v2/orgs/{id}/boards/export/jobs/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/boards/export/jobs/{id}/results"},
    {"method": "GET", "path": "v2/orgs/{id}/boards/export/jobs/{id}/tasks"},
    {"method": "GET", "path": "v2/orgs/{id}/boards/{id}/groups"},
    {"method": "GET", "path": "v2/orgs/{id}/cases"},
    {"method": "GET", "path": "v2/orgs/{id}/cases/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/cases/{id}/export-jobs"},
    {"method": "GET", "path": "v2/orgs/{id}/cases/{id}/legal-holds"},
    {"method": "GET", "path": "v2/orgs/{id}/cases/{id}/legal-holds/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/cases/{id}/legal-holds/{id}/content-items"},
    {"method": "GET", "path": "v2/orgs/{id}/content-logs/items"},
    {"method": "GET", "path": "v2/orgs/{id}/data-classification-settings"},
    {"method": "GET", "path": "v2/orgs/{id}/default_teams_settings"},
    {"method": "GET", "path": "v2/orgs/{id}/groups"},
    {"method": "GET", "path": "v2/orgs/{id}/groups/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/groups/{id}/members"},
    {"method": "GET", "path": "v2/orgs/{id}/groups/{id}/members/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/groups/{id}/teams"},
    {"method": "GET", "path": "v2/orgs/{id}/groups/{id}/teams/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/members"},
    {"method": "GET", "path": "v2/orgs/{id}/members/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/projects/{id}/groups"},
    {"method": "GET", "path": "v2/orgs/{id}/teams"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/boards/{id}/data-classification"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/data-classification-settings"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/groups"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/groups/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/members"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/members/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/projects"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/projects/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/projects/{id}/members"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/projects/{id}/members/{id}"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/projects/{id}/settings"},
    {"method": "GET", "path": "v2/orgs/{id}/teams/{id}/settings"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/miro#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
