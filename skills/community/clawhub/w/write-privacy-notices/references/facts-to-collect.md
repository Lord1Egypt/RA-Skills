# Facts to collect before writing

Read before drafting. Fill each line from the system itself or from the person who runs it. "Unknown" is a valid entry
but does not go on the page.

## Hosting
- Where the site or service runs, and who runs it.
- What the web server logs and for how long (access logs, error logs, journals).
- Whether a proxy, relay or CDN sits in front, and what it logs and keeps.
- Which third parties load on a page (fonts, scripts, images, embeds). Ideally none.

## The app or bot
- What it writes locally, and what it sends (update checks, reports, sync).
- What a report or "copy details" contains by default and with opt-ins.
- What the fallback and crash paths record.
- For a bot: which messages it reads, what it stores, and what it sends to a model provider.
- For a dataset: where it came from, which fields identify people, where copies and saved outputs live.

## Mail and support
- Who reads mail sent to the project's address, how long messages are kept, how they are deleted.
- Where support requests or issues are stored, and who can see them.

## Backups
- What is backed up, where, how often.
- How long backup sets are kept, and when data deleted from the live system leaves every backup.

## Accounts and payments (if any)
- What is stored per account, and what happens on deletion.
- Who processes payments, and what you receive from them.

## Contact and responsibility
- Who answers privacy questions, and how to reach them.

## Output of this step

A short list of confirmed facts, each with its source (a file, a command, the name of the person who confirmed it) and
the date. The notice is written from that list.
