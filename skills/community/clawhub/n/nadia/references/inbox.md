# Comments, DMs and reviews

What people wrote to the user's accounts, and the answers. **No reply, DM
or review reply is sent before the user's explicit yes on its exact text
and recipient.** With the default settings a DM, a public reply and a
comment deletion act on the first call, with no preview (except a DM sent
more than 24 hours after the person's last message, which always takes two
calls): the yes comes before the call. Reading asks nothing.

## 1. What waits

`inboxItems` is the whole inbox in one list, newest first: the comments
Nadia keeps (Instagram, Facebook Page, Threads, TikTok Business, Bluesky,
Mastodon, and YouTube for a channel that granted the permission), the
private conversations (Instagram, Messenger on a Facebook Page, Bluesky,
Mastodon) and the reviews of a Google Business Profile listing.

- `type`: `all` (default), `messages`, `comments` or `reviews`.
- `state`: `needs_reply` (default), `window_closed` (a conversation that
  waits but can no longer be answered), `done` or `all`.
- `label`: `question`, `lead`, `complaint`, `spam`, `thanks` or `other`.
- `workspaceId` or `integrationId` to narrow it, `since` for a date.

Show it grouped by channel, one line per row: who, when (local time), the
text, its label. Say how many wait per type. Start with questions, leads
and complaints; thanks and emojis last.

## 2. Read before answering

- **A DM**: `inboxList` with the channel (`box`: `needs_reply` by
  default; `username` for one person), then `inboxRead` with the
  channel and the `conversationId` for its last 50 messages. `replyWindowOpen` and
  `replyWindowClosesAt` say whether an answer can still go: Meta accepts
  one for 24 hours after the person's last message (up to 7 days for an
  answer written by hand, when the account has Human Agent). Closed: say
  so, only they can reopen it by writing again. Bluesky and Mastodon have
  no window. On Mastodon the text must name the person (`@name@server`,
  as `with` gives it) and nobody else: nothing is added to it.
- **A comment**: `commentsList` with the channel and the publication's
  `mediaId` gives the comments in short lines, oldest first (`from`, the
  start of the `text`, `replyTo`, `hidden`); `commentRead` with
  the same and a `commentId` gives one in full with its replies.
  `channelPublicationsList` lists the recent publications with their
  ids. On Bluesky, Mastodon and YouTube, `inboxItems` is where the
  comments are read.
- **Something seems missing** on Instagram or Messenger: `inboxPoll`
  with the channel reads the inbox now. It is not a pure read: the
  automations that were waiting on those messages move on and send what
  they would have answered. Say so and wait for the user's yes.

## 3. Write the answers

In the tone of the workspace's context (`workspaceList`), in the language
of the person, short. Never invent a fact, a price, a date or a link: ask
the user. Plain text. Limits: a DM is 1 to 1,000 characters; a public
reply 2,200 (150 on TikTok, 300 on Bluesky, 500 on Threads and most often
on Mastodon); a review reply 4,096 bytes.

Several rows: draft them all, then show one table and wait.

| To | On | Their message | The answer | How (DM / public reply / review) |
|---|---|---|---|---|

The user changes, drops or approves each line. Only the lines they said yes
to go out.

## 4. Send

- **A DM**: `inboxSend` with `integrationId`, `conversationId` (or
  `recipient`) and `text`. Only in a conversation that exists: an account
  cannot write first. It is read at once and cannot be taken back.
- **A public reply to a comment**: `commentReply` with `integrationId`,
  `commentId` and `message`. A new comment under a publication:
  `commentCreate` with its `mediaId` and `message`. Seen by everyone at
  once.
- **A reply to a Google review**: `reviewReplySend` with
  `integrationId`, `reviewId` and `message`. It replaces the reply already
  there, and always takes two calls: the first shows the review and the
  reply, the second sends after the user's yes.

A call answered with `needsConfirmation` sent nothing: show its preview,
get the yes, call again with its `confirmationToken`. A refusal: show
Nadia's message, do not retry blindly.

## 5. Tidy up

- **Nothing more to do on a row** (a thanks, something answered
  elsewhere): `inboxState` with `state: "done"` and the rows as
  `inboxItems` gave them (`integrationId`, `kind`, `id`), up to 100.
  Only Nadia's inbox changes. `needs_reply` puts a row back.
- **Hide a comment** (only its author still sees it):
  `commentModerate` with `integrationId`, `commentId` and
  `action: "hide"`; `unhide` shows it again.
  Reversible. Never on YouTube, Bluesky or Mastodon.
- **Delete a comment** on the platform, for good: `commentDelete`
  with `integrationId` and `commentId`, only on the user's request. On
  TikTok only the account's own comments. Not on Threads: hide it
  instead. Not on YouTube, Bluesky or Mastodon, where Nadia can neither
  delete nor hide a comment: the user does it on the network.
- **Take a review reply off**: `reviewReplyDelete`, only on the user's
  request, two calls as for the reply.

## 6. Answers that send themselves

Someone who comments a word and gets a link in DM is an automation, not an
answer written by hand: `automations.md`.
