# Reading Slack

Every command starts with the owner's profile: `slk <profile> …`. Add `--json --no-input`: stdout is one JSON value
(lists `{items, page, meta}`, one thing `{item, meta}`), everything else goes to stderr.

## Chats and people

- A chat is named by its Slack id (`C…`, `D…`, `G…`), `#channel-name`, or a person's name for a DM. A name that
  fits several chats is an error, not a choice: show them and ask. Never guess an id.
- A DM is `kind: "dialog"`; every channel and group DM is `kind: "group"`, with `provider_metadata.slack_kind`
  `public`, `private`, `mpim` or `im`, and `slack_shared: true` for a Slack Connect channel.
- People: `contacts show anna --json`, `contacts list --json`. Ids are `U…`.
- Who joined or left, topic and name changes: `chats events '#general' --json`. These are never listed as messages.

## Messages and threads

- A message id is Slack's `ts` (`1700000030.000100`): a string, pass it back unchanged. Cite the `msg:` ref.
- `messages list` is newest last. Pass `--limit`, a cursor from `page.next`, or a time query (`date>2d`).
- A root carries `thread_id` equal to its own id and `provider_metadata.reply_count`. `messages list '#general'
  topic:<root ts>` reads the whole thread, root first. A reply has `thread_root_id` set to the root's id. A reply also
  sent to the channel (`slack_subtype: "thread_broadcast"`) is listed once, as a reply.
- `messages show '#general' <ts>` opens one message (a reply too); `messages show <ref>` opens a `msg:` ref again.
- A message deleted in Slack after a sync stays in the local copy: Slack stops showing it and does not say so.

## Search

- `search messages '<words>'` asks Slack's own search and the local copy at once, with no sync first; `found_in`
  says where a hit came from. A `server` hit is not saved: `messages sync --query '<words>'` saves it.
- `--backend server` asks Slack only, `--backend archive` the local copy only. `chat:general` narrows to one chat.
- `search all` asks Slack for messages the same way; notes and `--discover` read only the local copy.
- Slack's search needs the `search:read` scope; without it the answer comes from the local copy and warns
  `server search incomplete`.
- `messages sync` continues where it stopped, and brings in new replies of threads up to `thread_window_days` (14 by
  default) old.

## Inbox

- `inbox` lists chats with unread messages and their newest ones: every DM and group DM (up to 40), the channels the
  owner follows (`config set inbox_channels "#general, #dev"`, or `inbox_all_channels true`), and any other channel
  only when a newer message mentions the owner, @here, @channel, @everyone or a user group they are in.
- In channels it also shows new replies in threads the owner follows that started in the last 14 days, among the
  channel's newest 100 messages; a reply carries `threadRootId`. Thread replies in DMs are not read.
- It asks for 15 seconds at most; `missing` says what it did not reach. Slack does not say which chats are muted:
  `--all` changes nothing. `chats list` has no counts.

## Files and bots

- A message's `attachments` list its files. `messages download '#general' <ts> --output-dir <dir>` saves them. The
  file's Slack link is never printed.
- A bot's message has `provider_metadata.slack_bot: true` and the bot's name as `sender_name`.

## Exit codes

Branch on the exit code, then `error.code` and `error.reason` on stderr, never on the text: `0` ok, `2` bad input or
something slk cannot do, `4` not signed in or the token was revoked (sign in again, do not retry), `5` not permitted
(the error names a missing scope), `6` not found, `8` a Slack rate limit, `14` unknown whether a write went.
