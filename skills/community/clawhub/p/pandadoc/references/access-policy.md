# PandaDoc access policy

An access policy limits which endpoints PandaDoc connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/pandadoc#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for PandaDoc: its 54 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create pandadoc --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "public/v1/logs"},
    {"method": "GET", "path": "public/v2/logs"},
    {"method": "GET", "path": "public/v1/sms-opt-outs"},
    {"method": "GET", "path": "public/v1/contacts"},
    {"method": "GET", "path": "public/v1/contacts/{id}"},
    {"method": "GET", "path": "public/v1/content-library-items"},
    {"method": "GET", "path": "public/v1/content-library-items/{id}"},
    {"method": "GET", "path": "public/v1/content-library-items/{id}/details"},
    {"method": "GET", "path": "public/beta/documents/search"},
    {"method": "GET", "path": "public/beta/documents/{id}/ai-metadata"},
    {"method": "GET", "path": "public/beta/documents/{id}/content"},
    {"method": "GET", "path": "public/beta/documents/{id}/summary"},
    {"method": "GET", "path": "public/v1/documents/{id}/attachments"},
    {"method": "GET", "path": "public/v1/documents/{id}/attachments/{id}"},
    {"method": "GET", "path": "public/v1/documents/{id}/attachments/{id}/download"},
    {"method": "GET", "path": "public/v2/documents/{id}/audit-trail"},
    {"method": "GET", "path": "public/beta/documents/{id}/docx-export-tasks/{id}"},
    {"method": "GET", "path": "public/v1/documents/{id}/download"},
    {"method": "GET", "path": "public/v1/documents/{id}/download-protected"},
    {"method": "GET", "path": "public/v1/documents/{id}/fields"},
    {"method": "GET", "path": "public/v1/documents/folders"},
    {"method": "GET", "path": "public/v1/documents/linked-objects"},
    {"method": "GET", "path": "public/v1/documents/{id}/linked-objects"},
    {"method": "GET", "path": "public/v1/documents/{id}/auto-reminders"},
    {"method": "GET", "path": "public/v1/documents/{id}/auto-reminders/status"},
    {"method": "GET", "path": "public/v1/documents/{id}/sections"},
    {"method": "GET", "path": "public/v1/documents/{id}/sections/uploads/{id}"},
    {"method": "GET", "path": "public/v1/documents/{id}/sections/{id}"},
    {"method": "GET", "path": "public/v2/documents/{id}/settings"},
    {"method": "GET", "path": "public/v1/forms"},
    {"method": "GET", "path": "public/v1/members"},
    {"method": "GET", "path": "public/v1/members/current"},
    {"method": "GET", "path": "public/v1/members/{id}"},
    {"method": "GET", "path": "public/v2/notary/notaries"},
    {"method": "GET", "path": "public/v2/notary/notarization-requests"},
    {"method": "GET", "path": "public/v2/notary/notarization-requests/{id}"},
    {"method": "GET", "path": "public/v2/product-catalog/items/search"},
    {"method": "GET", "path": "public/v2/product-catalog/items/{id}"},
    {"method": "GET", "path": "public/v1/documents"},
    {"method": "GET", "path": "public/v1/documents/{id}"},
    {"method": "GET", "path": "public/v1/documents/{id}/details"},
    {"method": "GET", "path": "public/v1/documents/{id}/esign-disclosure"},
    {"method": "GET", "path": "public/beta/templates/{id}/approval-workflow"},
    {"method": "GET", "path": "public/v1/templates/folders"},
    {"method": "GET", "path": "public/v1/templates/{id}/shares"},
    {"method": "GET", "path": "public/v2/templates/{id}/settings"},
    {"method": "GET", "path": "public/v1/templates"},
    {"method": "GET", "path": "public/v1/templates/{id}"},
    {"method": "GET", "path": "public/v1/templates/{id}/details"},
    {"method": "GET", "path": "public/v1/users"},
    {"method": "GET", "path": "public/v1/users/{id}"},
    {"method": "GET", "path": "public/v1/workspaces"},
    {"method": "GET", "path": "public/v1/webhook-events"},
    {"method": "GET", "path": "public/beta/privacy-settings/workspaces/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/pandadoc#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
