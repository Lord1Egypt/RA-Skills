# Action1 access policy

An access policy limits which endpoints Action1 connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/action1#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Action1: its 68 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create action1 --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "api/3.0/setting-templates/all"},
    {"method": "GET", "path": "api/3.0/setting-templates/all/{id}"},
    {"method": "GET", "path": "api/3.0/settings/all"},
    {"method": "GET", "path": "api/3.0/settings/all/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/agent-deployment/{id}"},
    {"method": "GET", "path": "api/3.0/audit/events"},
    {"method": "GET", "path": "api/3.0/audit/events/{id}"},
    {"method": "GET", "path": "api/3.0/audit/export"},
    {"method": "GET", "path": "api/3.0/data-sources/all"},
    {"method": "GET", "path": "api/3.0/data-sources/all/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/deployers/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/deployers/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/logs/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/groups/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/groups/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/groups/{id}/{id}/contents"},
    {"method": "GET", "path": "api/3.0/endpoints/managed/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/managed/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/endpoints/managed/{id}/{id}/missing-updates"},
    {"method": "GET", "path": "api/3.0/endpoints/status/{id}"},
    {"method": "GET", "path": "api/3.0/enterprise"},
    {"method": "GET", "path": "api/3.0/installed-software/{id}/data"},
    {"method": "GET", "path": "api/3.0/installed-software/{id}/data/{id}"},
    {"method": "GET", "path": "api/3.0/installed-software/{id}/errors"},
    {"method": "GET", "path": "api/3.0/automations/instances/{id}"},
    {"method": "GET", "path": "api/3.0/automations/instances/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/automations/instances/{id}/{id}/endpoint-results"},
    {"method": "GET", "path": "api/3.0/automations/instances/{id}/{id}/endpoint-results/{id}/details"},
    {"method": "GET", "path": "api/3.0/organizations"},
    {"method": "GET", "path": "api/3.0/reportdata/{id}/{id}/data"},
    {"method": "GET", "path": "api/3.0/reportdata/{id}/{id}/data/{id}/drilldown"},
    {"method": "GET", "path": "api/3.0/reportdata/{id}/{id}/data/{id}/export"},
    {"method": "GET", "path": "api/3.0/reportdata/{id}/{id}/errors"},
    {"method": "GET", "path": "api/3.0/reportdata/{id}/{id}/export"},
    {"method": "GET", "path": "api/3.0/reports/all"},
    {"method": "GET", "path": "api/3.0/reports/all/{id}"},
    {"method": "GET", "path": "api/3.0/me/report-subscriptions"},
    {"method": "GET", "path": "api/3.0/permissions"},
    {"method": "GET", "path": "api/3.0/roles"},
    {"method": "GET", "path": "api/3.0/roles/{id}"},
    {"method": "GET", "path": "api/3.0/roles/{id}/users"},
    {"method": "GET", "path": "api/3.0/automations/schedules/{id}"},
    {"method": "GET", "path": "api/3.0/automations/schedules/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/automations/schedules/{id}/{id}/deployment-statuses"},
    {"method": "GET", "path": "api/3.0/scripts/all"},
    {"method": "GET", "path": "api/3.0/scripts/all/{id}"},
    {"method": "GET", "path": "api/3.0/search/{id}"},
    {"method": "GET", "path": "api/3.0/software-repository/{id}"},
    {"method": "GET", "path": "api/3.0/software-repository/{id}/match-conflicts"},
    {"method": "GET", "path": "api/3.0/software-repository/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/software-repository/{id}/{id}/match-conflicts"},
    {"method": "GET", "path": "api/3.0/software-repository/{id}/{id}/versions/{id}"},
    {"method": "GET", "path": "api/3.0/subscription/enterprise"},
    {"method": "GET", "path": "api/3.0/subscription/usage/enterprise"},
    {"method": "GET", "path": "api/3.0/subscription/usage/organizations"},
    {"method": "GET", "path": "api/3.0/subscription/usage/organizations/{id}"},
    {"method": "GET", "path": "api/3.0/updates/{id}"},
    {"method": "GET", "path": "api/3.0/updates/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/updates/{id}/{id}/versions/{id}/endpoints"},
    {"method": "GET", "path": "api/3.0/me"},
    {"method": "GET", "path": "api/3.0/users"},
    {"method": "GET", "path": "api/3.0/users/{id}"},
    {"method": "GET", "path": "api/3.0/users/{id}/roles"},
    {"method": "GET", "path": "api/3.0/CVE-descriptions/{id}"},
    {"method": "GET", "path": "api/3.0/vulnerabilities/{id}"},
    {"method": "GET", "path": "api/3.0/vulnerabilities/{id}/{id}"},
    {"method": "GET", "path": "api/3.0/vulnerabilities/{id}/{id}/endpoints"},
    {"method": "GET", "path": "api/3.0/vulnerabilities/{id}/{id}/remediations"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/action1#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
