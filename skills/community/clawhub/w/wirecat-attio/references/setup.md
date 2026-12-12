# Setting attio up

## Signing in

Only the owner signs in, in their own terminal: `attio work session start` reads an Attio access token hidden or from
stdin. Never ask for the token, and never pass it as an argument or put it in a file for them.
`attio work session status --check --json` says which workspace the profile reads.

## Scopes

The token is made with `record_permission:read-write`, `object_configuration:read`, `user_management:read`,
`note:read-write` and `task:read-write`, so `attio` reads and writes. An owner who wants it read only gives `:read`
in place of each `:read-write`, or runs `attio config set writes off`. A refused scope or a write turned off is the
owner's to change: tell them, do not retry.

## What is set up

`attio doctor --json` says what is set up and needs no account. `attio work store status --json` says how old the
copy is.
