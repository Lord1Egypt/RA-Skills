# Writing in Slack

Every write is seen by everyone in the conversation. Write only what the owner asked for, in this exact
conversation. Every command starts with the owner's profile: `slk <profile> …`.

## What writes

`messages send|edit|delete|pin|unpin|link`, `reactions add|remove`, `chats mark-read|join|leave`, and the `api`
writes. `effects.remote: "write"` in `commands <path> --json` marks a write.

## Rules

- A write asks for the same permission key as the command that would do it (`messages.send` for
  `api chat post-message`). A refusal with exit 5 is the owner's decision.
- Exit 14 means the outcome is unknown, not permission to retry: read the conversation first.

## Sending

- Text goes as typed, with `&`, `<` and `>` escaped. `--md` turns Markdown into Slack's mrkdwn (bold, italic, strike,
  code, links, quotes); underline and spoilers are refused.
- `--reply-to <ts>` answers in that message's thread. `--file` uploads a file into the chat.
- A person with no DM yet gets one when you send to them by name.
- `messages delete` needs `--for-everyone`: Slack deletes for everyone in the chat or not at all.

## Reactions and chats

- A reaction is Slack's emoji name: `thumbsup` or `:eyes:`; a skin tone is part of the name: `thumbsup::skin-tone-2`.
- `reactions remove` takes off the owner's reactions on the message. `chats join` takes a public channel.

## The api group

`slk <profile> api <group> <method>` calls any Slack Web API method as the owner, one command per method:
`slk <profile> api conversations history --channel C0… --json`. Use it only for what the commands above do not do.
