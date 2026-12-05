# Output and exit codes

Add `--json` and read stdout: one JSON value, warnings on stderr. An error goes to stderr as
`{"error": {"code", "reason", "message", "details"}}` with stdout empty. Branch on the exit code and `reason`, never on
the text. A list is `{ "items", "page", "meta" }`, one record is `{ "item", "meta" }`.

| Exit | What to do |
|---:|---|
| 2 | Bad input: fix it. Also "name a profile", with `details.profiles`. |
| 3 | Bad settings: `hubspot doctor` says how to fix them. |
| 4 | Not signed in, or the key was revoked (`session.expired`). Only the owner signs in. |
| 5 | Refused. Tell the owner; do not work around it. |
| 6 | Not found. |
| 7 | The write asks first and nobody answered. Stop and ask the owner. |
| 8 | Rate limit: `hubspot.rate-limit` waits seconds; `hubspot.daily-limit` lasts until the account's midnight, so do not retry that one today. |
| 14 | `outcome_unknown`: the write may have happened. Read the record before you repeat it. |
| 15 | Conflict: read the record before you write. |
