# Writing to the CRM

The boundaries in [SKILL.md](../SKILL.md) hold for every write here: only the exact change the owner asked for, and
never `--yes` on your own.

## The write commands

- `deals create|update|move|close|delete`, `people create|update` and `organizations create|update` change records
  and store HubSpot's answer. A key without write scopes changes nothing.
- **A note or a task** on a deal, a contact or a company is
  `activities create comment|task --subject deal:12 --subject person:crm:<HubSpot id>`, with `--text` for a note and
  `--title` (and `--due`, `--owner`) for a task; `activities close tasks:<id>` marks a task done.
- `deal:12` and `person:5` are the store's refs, as `deals show` gives them; `person:crm:<id>` takes HubSpot's own
  id, from `people list` or `organizations list`.
- **A deal's contacts and company** go through `api associations-default-replace`, whose ids are HubSpot's
  (`external_id` in `deals show`), never a `deal:` ref.
- **`--email` and `--phone` replace the whole list** and `--name` both name parts: one `--phone` clears the mobile
  number.

## Before and after a write

- Run it with `--dry-run` first: it names each permission key it checks and sends nothing.
- An `outcome_unknown` write may have happened: read the record before repeating it.
- **Exit `5` is the owner's decision, not a fault.** Do not work around a refused write or read with settings,
  another profile or another command. Say what was refused and why.

## Over MCP

Every write goes through the owner's permissions: a delete and every `api` write ask first at a terminal, while over
MCP `ask` lets the write run and only `deny` stops one. Before an agent gets the CRM over MCP, tell the owner to set
`deny` or `readonly` for each write that must not happen without them. `session start`, `session end` and adding a
timer are refused over MCP: ask the owner to run them in a terminal.
