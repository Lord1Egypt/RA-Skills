# Setting hubspot up

## Signing in

Only the owner signs in, in their own terminal: `hubspot work session start --owner <id>` reads a service key or a
private app token hidden or from stdin, and `--owner` names which HubSpot owner is them. Never pick an owner for
them. Never ask for the key, and never pass it as an argument or put it in a file for them.
`hubspot work session status --check --json` says which account (`account`, the portal id) the profile reads. A second
profile on the same account is refused (`session.duplicate`).

## Scopes

The key needs read and write scopes: `crm.objects.{contacts,companies,deals,owners}.read`,
`crm.schemas.{contacts,companies,deals}.read`, `sales-email-read` for logged e-mails, and
`crm.objects.{contacts,companies,deals}.write`. An owner who wants `hubspot` read only runs
`hubspot config set writes off` or leaves the write scopes out. A `hubspot.scope-missing` error names the scope to
add: tell the owner, do not retry.

## What is set up

`hubspot doctor --json` says what is set up and needs no account. `hubspot work store status --json` says how old the
copy is.
