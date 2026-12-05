# Pages, rows and comments

Live reads and writes on Notion. Every command here starts with the owner's profile: `notion <profile> …`.

## Read

- `documents get <page> --json` answers the page as Markdown in `item.markdown`, with `item.sha256`. When
  `item.truncated` is true, the blocks in `missing_block_ids` are not shared with the token.
- `documents check <page> --expected-fingerprint <sha256> --json` answers `changed` without reading the text.
- `databases list --json` lists the databases the token sees, one row per data source; follow `page.next` for more.
- `rows list <database> --filter Status=Open --json` lists rows live; a row must match every `--filter`.

## Change a page

- `--payload` changes only the parts named. Each `old` must be on the page exactly once; add `"all": true` to change
  every place it is. `meta.complete: false` with `no_match` in `item.warnings` means a part was not made.
- A `conflict` with reason `mirror.remote-changed` means someone changed the page since you read it: read it again
  and redo the edit on the new text.
- `--file` or `--text` replaces the whole text. Read it with `documents get` first and keep every `<page>` and
  `<database>` tag: a tag left out is a child page or database Notion would delete. A refusal with reason
  `notion.text-refused` most often means exactly that. Pass `--allow-deleting-content` only when the owner asked.
- `documents delete <page>` moves a page to Notion's trash; `documents restore <page>` brings it back.
- An `outcome_unknown` error means the write may have happened: read the page before you repeat it.

## Pages and rows

- `documents create --parent <page>` makes a page under another one; `--into <database>` adds a row.
- Read the property names, status options and templates with `databases show` first. `--from-template` fills a row
  from a template after Notion answers, so `template_pending: true` says the text comes a moment later.
- A refusal with reason `notion.data-source-ambiguous` lists `data_source_ids`: ask the owner which one, and give it
  in place of the database.
- `documents move <page> --parent <page>` files a page under another page, `--into <database>` puts it into a
  database. `documents rename <page> '<title>'` sets its title.

## Comments

- `comments edit <comment>` and `comments delete <comment>` work only on comments this connection posted. A refusal
  with reason `notion.not-own-comment` means someone else wrote it: tell the owner. `previous_text` in the answer is
  the text it had.

## Profiles

- A refusal with reason `profile.account-taken` or `profile.other-account` means the token belongs to another
  profile's Notion connection. Tell the owner which profile the error names; never sign a profile out yourself.
- `session status --check --json` says whether the token works, and for which workspace.
