# Writing to the CRM

The boundaries in [SKILL.md](../SKILL.md) hold for every write here: only the exact change the owner asked for, and
never `--yes` on your own.

## The write commands

- `deals create|update|move|close|delete` and `people create|update` change records and store Attio's answer.
  Companies go through `api`.
- `activities create comment|task --subject deal:12` adds a note (one `--subject`) or a task, and
  `activities close task:<id>` marks it done.
- `--email` and `--phone` replace the whole list.
- A deal's currency is the workspace's own; another `--currency` is refused.

## Before and after a write

- Every change asks first at a terminal. Without one it answers exit `7` until the owner says yes: `--yes` is the
  owner's word, never yours.
- Run a write with `--dry-run` first: it names each permission key it checks and sends nothing.
- An `outcome_unknown` write may have happened: read the record before repeating it.
- A refusal (exit `5` or `7`) is the owner's decision: do not work around it with settings, `api`, another profile or
  another command.

## Over MCP

Over MCP `ask` does not ask: the write goes ahead, and only `deny` stops one. Before an agent gets the CRM over MCP,
tell the owner to set `deny` for each write that must not happen without them (for example
`api.objects-records-delete=deny`).
