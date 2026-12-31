# mailcrawl 📬 — Which “final” did we send?

![MailCrawl skill for searching archived mail](assets/readme-banner-unnumbered.jpg)

Ask an agent to find a conversation in your local MailCrawl archive. The skill teaches the agent how to search and cite results. It has no Gmail credentials.

## Install

1. [Install the MailCrawl CLI](https://github.com/TheAngryPit/mailcrawl#install) on the machine your agent uses. Try its temporary sample first.
2. [Import your own export](https://github.com/TheAngryPit/mailcrawl/blob/main/docs/IMPORTING.md) when you are ready. The temporary example cleans up after itself.
3. Review the [skill instructions](SKILL.md) and install [@theangrypit/mailcrawl](https://clawhub.ai/theangrypit/skills/mailcrawl) in your host. Check where the host sends tool results.

The skill and CLI have separate versions. Incremental sync needs a CLI with `sync` in its help. A local search needs no Gmail connection.

## MailCrawl Blood 0.11.0

On Apple silicon with macOS 15 or later, install the native edition with `brew install theangrypit/tap/mailcrawl-blood`. Check `mailcrawl-blood --help`. If the tap does not list the formula, the [signed release](https://github.com/TheAngryPit/mailcrawl/releases/tag/blood-0.11.0) includes a standalone `bin/mailcrawl`. Use its explicit path for that edition. Tell your agent which archive and configuration to use. Both editions can coexist.

Keyword search needs no model. Ask for `mailcrawl-embeddings status` to see local options. Connecting a service, downloading a model and indexing an account each require your permission. The upgrade instructions below apply to the Python CLI.

## Check local coverage

MailCrawl CLI 0.2.1 or later can report message counts and the last confirmed sync without a Gmail request. Ask the agent to check the selected local archive first. On macOS, use CLI 0.2.2 or later to [register an archive](https://github.com/TheAngryPit/mailcrawl/blob/v0.2.2/docs/CRAWLBAR.md) when CrawlBar already lists MailCrawl. Custom registrations are preserved. Installing the skill leaves Gmail and CrawlBar settings alone.

## Before opening an older archive

Starting with MailCrawl 0.2.3, the first writable open of an older archive saves a private SQLite snapshot and validates the migration. Even `stats` can start it. Use the read-only MCP tools for an archive search that must leave local data untouched.

The archive owner can [rehearse the upgrade and recover a separate copy](https://github.com/TheAngryPit/mailcrawl/blob/v0.2.3/docs/INSTALL.md#upgrade-or-roll-back). Snapshots can retain mail after `forget`. Review them separately when removing data.

## Quick start

> Search only my local personal archive. Which version did we approve for printing? Cite the date and thread ID. Don’t contact Gmail.

Expect a reference to a matching conversation or an explanation of what the archive covers. A missing result cannot prove that a message never arrived.

## License

[MIT-0](LICENSE) for the skill and [MIT](https://github.com/TheAngryPit/mailcrawl/blob/main/LICENSE) for the CLI.
