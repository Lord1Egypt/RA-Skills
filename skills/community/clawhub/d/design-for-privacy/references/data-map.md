# Data map

Read when mapping data. One row per place a person's data passes through. Fill it before the feature ships and update
it in the change that alters the data.

| Place | What exactly | Where it goes | How it is transformed | Expires |
|---|---|---|---|---|
| App settings file | preferences | the person's own machine | none | until they delete it |
| Crash note | build id, OS, stack locations | their machine; sent only if they choose | paths removed | newest five kept |
| Bug report | text they write plus chosen diagnostics | shown first; sent only on confirm | free text opt-in | six months |
| Update check | app version | release host | no identifier | not kept |
| Site page load | request | host's journal | no referrer, no query string logged | 30 days |
| Support mail | their message | mailbox | none | deleted once handled |
| Bot chat | messages addressed to the bot | the bot's log | user id hashed | 30 days |
| Survey dataset | answers, one column of emails | analysis notebook | emails dropped on load; outputs saved without them | project end |

## Questions per row

- Is each field needed for the purpose? If not, remove it rather than hide it.
- Could it hold something personal by accident (a path, a file name, free text, a query string)?
- What does the fallback or error path record?
- Who else holds a copy (relay, backup, third party), and does their retention fit yours?
- Does the privacy page say exactly this?
