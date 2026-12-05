# Connecteam access policy

An access policy limits which endpoints Connecteam connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/connecteam#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Connecteam: its 68 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create connecteam --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "me"},
    {"method": "GET", "path": "assets/v1/asset/{id}"},
    {"method": "POST", "path": "attachments/v1/files/download-url"},
    {"method": "GET", "path": "attachments/v1/files/{id}"},
    {"method": "GET", "path": "time-clock/breadcrumbs/v1/report/{id}"},
    {"method": "GET", "path": "time-clock/breadcrumbs/v1/report/{id}/download"},
    {"method": "GET", "path": "chat/v1/conversations"},
    {"method": "GET", "path": "company-policies/v1/pay-rule-policies"},
    {"method": "GET", "path": "company-policies/v1/pay-rule-policies/{id}/assignments"},
    {"method": "GET", "path": "company-policies/v1/pay-rules"},
    {"method": "GET", "path": "company-policies/v1/scheduling-rule-policies"},
    {"method": "GET", "path": "company-policies/v1/scheduling-rule-policies/{id}/assignments"},
    {"method": "GET", "path": "company-policies/v1/users/{id}/scheduling-rule-policies"},
    {"method": "GET", "path": "company-policies/v1/users/{id}/working-hours"},
    {"method": "GET", "path": "company-policies/v1/working-hours-policies"},
    {"method": "GET", "path": "daily-info/v1/daily-note/{id}"},
    {"method": "GET", "path": "documents/v1/documents"},
    {"method": "GET", "path": "documents/v1/user-documents"},
    {"method": "GET", "path": "forms/v1/forms"},
    {"method": "GET", "path": "forms/v1/forms/{id}"},
    {"method": "GET", "path": "forms/v1/forms/{id}/form-submissions"},
    {"method": "GET", "path": "forms/v1/forms/{id}/form-submissions/{id}"},
    {"method": "GET", "path": "forms/v1/forms/{id}/questions/{id}"},
    {"method": "GET", "path": "jobs/v1/custom-fields"},
    {"method": "GET", "path": "jobs/v1/jobs"},
    {"method": "GET", "path": "jobs/v1/jobs/{id}"},
    {"method": "GET", "path": "onboarding/v1/packs"},
    {"method": "GET", "path": "onboarding/v1/packs/{id}/assignments"},
    {"method": "GET", "path": "pay-rates/v1/pay-rates"},
    {"method": "GET", "path": "publishers/v1/publishers"},
    {"method": "GET", "path": "sales/v1/daily-sales"},
    {"method": "GET", "path": "sales/v1/locations"},
    {"method": "GET", "path": "scheduler/v1/schedulers"},
    {"method": "GET", "path": "scheduler/v1/schedulers/user-unavailability"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/custom-fields"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/shift-layers"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/shift-layers/{id}/values"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/shifts"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/shifts/auto-assign/{id}"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/shifts/{id}"},
    {"method": "GET", "path": "scheduler/v1/schedulers/{id}/unavailabilities"},
    {"method": "GET", "path": "scheduler/v2/schedulers/user-unavailability"},
    {"method": "GET", "path": "scheduler/v2/schedulers/{id}/shifts"},
    {"method": "GET", "path": "scheduler/v2/schedulers/{id}/shifts/auto-assign/{id}"},
    {"method": "GET", "path": "scheduler/v2/schedulers/{id}/shifts/{id}"},
    {"method": "GET", "path": "tasks/v1/taskboards"},
    {"method": "GET", "path": "tasks/v1/taskboards/{id}/labels"},
    {"method": "GET", "path": "tasks/v1/taskboards/{id}/tasks"},
    {"method": "GET", "path": "tasks/v1/taskboards/{id}/tasks/{id}/sub-tasks"},
    {"method": "GET", "path": "time-clock/v1/time-clocks"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/geofences"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/geofences/{id}"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/manual-breaks"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/shift-attachments"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/time-activities"},
    {"method": "GET", "path": "time-clock/v1/time-clocks/{id}/timesheet"},
    {"method": "GET", "path": "time-off/v1/policy-types"},
    {"method": "GET", "path": "time-off/v1/policy-types/{id}/balances"},
    {"method": "GET", "path": "time-off/v1/requests"},
    {"method": "GET", "path": "users/v1/custom-field-categories"},
    {"method": "GET", "path": "users/v1/custom-fields"},
    {"method": "GET", "path": "users/v1/custom-fields/{id}/options"},
    {"method": "GET", "path": "users/v1/pending-users"},
    {"method": "GET", "path": "users/v1/performance-indicators"},
    {"method": "GET", "path": "users/v1/smart-group-segments"},
    {"method": "GET", "path": "users/v1/smart-groups"},
    {"method": "GET", "path": "users/v1/users"},
    {"method": "GET", "path": "users/v1/users/{id}/assignments"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/connecteam#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
