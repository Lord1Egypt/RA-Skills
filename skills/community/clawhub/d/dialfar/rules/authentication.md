# Keys and permissions

Every request sends `Authorization: Bearer $DIALFAR_API_KEY`. A key belongs to one account and reads only that account. In a team, it reads the team's balance and what the person's role lets them see.

## The key

- It starts with `df_`. Dialfar shows it once, when it is created, and stores only a hash of it.
- The user creates and revokes keys on https://dialfar.com under Settings → AI & MCP API keys. The API has no endpoint for keys.
- The account's email address has to be confirmed. Until then every request answers `403`.

## Permissions

| Permission | What it allows |
| --- | --- |
| `balance:read` | Number lookups, countries, estimates, support numbers, numbers to rent and the balance. Always included |
| `calls:make` | Reading calls, contacts, call lists, phone numbers, received texts and transcripts |
| `account:write` | Saving contacts and creating call lists |

`calls:make` does not let you place a call, despite its name. Nothing in the API does.

A request without its permission answers `403 forbidden` and names the one it needs. Permissions of a key can't be changed: the user creates a new key and revokes the old one.

## Care

Never repeat the key back, write it to a file the user didn't ask for, or send it to any host but `dialfar.com`. On `401`, stop and tell the user to check `DIALFAR_API_KEY` instead of trying again.
