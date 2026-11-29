# Google Workspace Admin access policy

An access policy limits which endpoints Google Workspace Admin connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/google-workspace-admin#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Google Workspace Admin: its 45 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create google-workspace-admin --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "admin/directory/v1/groups/{id}/aliases"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/aliases"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/asps"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/asps/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/buildings"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/buildings/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/calendars"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/calendars/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}/chrome/printServers"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}/chrome/printServers/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}/chrome/printers"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}/chrome/printers/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}/chrome/printers:listPrinterModels"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/chromeos"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/chromeos/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customers/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/chromeos/{id}/commands/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/chromeos:countChromeOsDevices"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/domainaliases"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/domainaliases/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/domains"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/domains/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/features"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/resources/features/{id}"},
    {"method": "GET", "path": "admin/directory/v1/groups"},
    {"method": "GET", "path": "admin/directory/v1/groups/{id}"},
    {"method": "GET", "path": "admin/directory/v1/groups/{id}/hasMember/{id}"},
    {"method": "GET", "path": "admin/directory/v1/groups/{id}/members"},
    {"method": "GET", "path": "admin/directory/v1/groups/{id}/members/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/mobile"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/devices/mobile/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/orgunits"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/orgunits/{id}"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/photos/thumbnail"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/roles/ALL/privileges"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/roleassignments"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/roleassignments/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/roles"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/roles/{id}"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/schemas"},
    {"method": "GET", "path": "admin/directory/v1/customer/{id}/schemas/{id}"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/tokens"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}/tokens/{id}"},
    {"method": "GET", "path": "admin/directory/v1/users"},
    {"method": "GET", "path": "admin/directory/v1/users/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/google-workspace-admin#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
