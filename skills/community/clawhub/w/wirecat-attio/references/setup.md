# Setting attio up

## Signing in

Only the owner signs in, in their own terminal: `attio work session start` reads an Attio access token hidden or from
stdin. Never ask for the token, and never pass it as an argument or put it in a file for them.
`attio work session status --check --json` says which workspace the profile reads.

## Scopes

The token needs three read scopes: `record_permission:read`, `object_configuration:read` and `user_management:read`.
A write (`deals create`, `people update`, an `api` write) also needs `record_permission:read-write`, and a note or a
task `note:read-write` or `task:read-write`, which the owner may leave out. A refused scope is the owner's to add:
tell them, do not retry.

## What is set up

`attio doctor --json` says what is set up and needs no account. `attio work store status --json` says how old the
copy is.
