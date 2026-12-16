---
name: write-clean-code
description: Writes and changes code, scripts and configuration so that someone other than the first user can read, extend and reuse it. Use when writing or changing code, when naming a function, module, setting, command, file, message or data field, and when asked to clean up or generalise code.
---

# Write clean code

Code is read and changed far more often than it is written, usually by someone who was not there. Size the effort to
the change: a five-line script needs honest names and a clear failure, not a changelog. The project's conventions come
first; do not restructure code you were not asked to touch.

## The work

**Name things for what they do, not where they started.** The commonest slip is naming something after the first setup
met: the user who asked, the machine, the agent or vendor, the folder, the ticket. The name lies once a second user,
provider or machine appears. Name each function, module, setting, command, file, message and data field after what it
does or the role it plays, and put the specifics in configuration or data, with today's setup as one value.

Quick test: would the name still be right for a second user, a second provider, another machine? If not, rename it or
move the specific part out into a setting.

| Named for one setup | Named for its role |
|---|---|
| `send_alices_weekly_report()` (web service) | `send_report(recipient, schedule)`; Alice is data |
| `backup_to_garage_nas.sh` (script) | `backup.sh`, target in `BACKUP_TARGET` |
| `post_to_dev_channel()` (chat bot) | `post_to_channel(channel_id)`; the channel is a setting |
| `OpenAiTranscriber` used by callers (app) | `Transcriber`; `OpenAiTranscriber` is one adapter |

Before finishing, search what you wrote or touched for the first setup's names (users, hosts, vendors, folders,
tickets, hard-coded paths, channel ids, branch names). Each hit in code is a rename or a move to configuration.

**Fail visibly.** Stop on bad input with a message naming what failed and what to do. Never swallow an error or invent
a default. A background job that stops must tell someone (a message, a non-zero exit, an alert).

**Use what the project has.** Run its formatter, linter, type checker and tests; with none, propose one in your report
rather than adding it unasked. Read the current official documentation for the version in use instead of relying on
memory.

**Leave no leftovers.** Remove code, flags, files and dependencies your change made unused; ask before removing
anything else.

Small units, logging, comments and scale: [references/everyday-rules.md](references/everyday-rules.md).

## Traps

- Without a second real case (one that exists or is agreed, not imagined), add no options, parameters, plugin layers or interfaces: a general name on simple code.
- A genuinely vendor-specific adapter keeps the vendor's name. Settings, sample data and tests may be specific.
- If a request conflicts with this, say so once, then follow the decision of whoever asked.

## Done when

The search found no setup-specific names left in code, changed behaviour has a test that fails without it or a shown
run ([run-tests](../run-tests/SKILL.md)), and the docs you made wrong are updated. A version bump or changelog applies
only where the project has them ([ship-release](../ship-release/SKILL.md)).

## Read more

- [references/naming-for-roles.md](references/naming-for-roles.md): when naming something new or searching for
  setup-specific names; more pairs and a search command.
- [references/everyday-rules.md](references/everyday-rules.md): when writing new code or
  reviewing code quality.
